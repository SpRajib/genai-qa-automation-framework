"""Generate positive, negative, and boundary JSON test data using GenAI."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from ai_generator.scenario_generator import ROOT_DIR, _call_llm, _load_settings, _strip_code_fences

DEFAULT_OUTPUT = ROOT_DIR / "test_data" / "generated_data.json"

REQUIRED_KEYS = {"positive_cases", "negative_cases", "boundary_cases", "ui_login_cases"}


def _default_dataset(endpoint: str) -> dict[str, Any]:
    return {
        "endpoint": endpoint,
        "generated_by": "ai_generator (deterministic fallback)",
        "positive_cases": [
            {
                "case_id": "pos_standard_user",
                "description": "Valid standard user payload with all required fields",
                "payload": {
                    "name": "Ada Lovelace",
                    "username": "adalovelace",
                    "email": "ada.lovelace@example.com",
                    "age": 36,
                },
                "expected_status": 201,
            },
            {
                "case_id": "pos_unicode_name",
                "description": "Valid user with international Unicode characters in name",
                "payload": {
                    "name": "José García-Márquez",
                    "username": "jgarcia",
                    "email": "jose.garcia@example.org",
                    "age": 28,
                },
                "expected_status": 201,
            },
        ],
        "negative_cases": [
            {
                "case_id": "neg_missing_email",
                "description": "Payload missing email field",
                "payload": {
                    "name": "Missing Email User",
                    "username": "noemail",
                    "age": 25,
                },
                "expected_status_strict_api": 400,
                "expected_status_mock_api": 201,
            },
            {
                "case_id": "neg_invalid_age_type",
                "description": "Payload with string instead of integer for age",
                "payload": {
                    "name": "Type Mismatch",
                    "username": "typemismatch",
                    "email": "type@example.com",
                    "age": "twenty-five",
                },
                "expected_status_strict_api": 400,
                "expected_status_mock_api": 201,
            },
        ],
        "boundary_cases": [
            {
                "case_id": "bnd_empty_name",
                "description": "Empty string for name",
                "payload": {
                    "name": "",
                    "username": "emptyname",
                    "email": "empty@example.com",
                    "age": 20,
                },
                "expected_status_strict_api": 400,
                "expected_status_mock_api": 201,
            },
            {
                "case_id": "bnd_age_zero",
                "description": "Minimum boundary age = 0",
                "payload": {
                    "name": "Zero Age",
                    "username": "agezero",
                    "email": "zero@example.com",
                    "age": 0,
                },
                "expected_status_strict_api": 400,
                "expected_status_mock_api": 201,
            },
            {
                "case_id": "bnd_age_negative",
                "description": "Negative boundary age = -1",
                "payload": {
                    "name": "Negative Age",
                    "username": "ageneg",
                    "email": "neg@example.com",
                    "age": -1,
                },
                "expected_status_strict_api": 400,
                "expected_status_mock_api": 201,
            },
            {
                "case_id": "bnd_age_overflow",
                "description": "Upper boundary age = 150",
                "payload": {
                    "name": "Overflow Age",
                    "username": "age150",
                    "email": "age150@example.com",
                    "age": 150,
                },
                "expected_status_strict_api": 400,
                "expected_status_mock_api": 201,
            },
            {
                "case_id": "bnd_long_name_256",
                "description": "256-character max-length boundary string for name",
                "payload": {
                    "name": "A" * 256,
                    "username": "longname256",
                    "email": "long256@example.com",
                    "age": 30,
                },
                "expected_status_strict_api": 400,
                "expected_status_mock_api": 201,
            },
            {
                "case_id": "bnd_special_chars",
                "description": "Special characters and SQL-like metacharacters in name",
                "payload": {
                    "name": "O'Reilly <script>alert(1)</script> --;",
                    "username": "specialchars",
                    "email": "special+tag@example.com",
                    "age": 42,
                },
                "expected_status_strict_api": 400,
                "expected_status_mock_api": 201,
            },
        ],
        "ui_login_cases": [
            {
                "case_id": "ui_pos_standard_user",
                "username": "standard_user",
                "password": "secret_sauce",
                "should_succeed": True,
                "expected_error": "",
            },
            {
                "case_id": "ui_neg_locked_out_user",
                "username": "locked_out_user",
                "password": "secret_sauce",
                "should_succeed": False,
                "expected_error": "Sorry, this user has been locked out.",
            },
            {
                "case_id": "ui_neg_wrong_password",
                "username": "standard_user",
                "password": "wrong_password_123",
                "should_succeed": False,
                "expected_error": "Username and password do not match",
            },
            {
                "case_id": "ui_bnd_empty_credentials",
                "username": "",
                "password": "",
                "should_succeed": False,
                "expected_error": "Username is required",
            },
        ],
    }


def generate_test_data(endpoint: str, provider: str | None = None) -> dict[str, Any]:
    """Generate structured JSON test data via LLM, falling back to deterministic data."""
    cfg = _load_settings()
    selected_provider = provider or cfg.get("ai", {}).get("provider", "mock")

    prompt = (
        f"Generate JSON test data for endpoint: {endpoint}\n"
        "Output ONLY valid JSON with top-level keys: "
        "'endpoint', 'generated_by', 'positive_cases', 'negative_cases', 'boundary_cases', 'ui_login_cases'. "
        "Include boundary values such as empty strings, 256-char strings, age=0, age=-1, age=150, and special characters."
    )

    raw = _call_llm(prompt, selected_provider, cfg)
    if raw:
        try:
            parsed = json.loads(_strip_code_fences(raw))
            if REQUIRED_KEYS.issubset(parsed.keys()):
                return parsed
        except json.JSONDecodeError:
            pass

    return _default_dataset(endpoint)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate parameterized JSON test data.")
    parser.add_argument(
        "--endpoint",
        default="POST /users (name, username, email, age)",
        help="Endpoint specification",
    )
    parser.add_argument("--provider", choices=["gemini", "openai", "mock"], default=None)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    dataset = generate_test_data(args.endpoint, provider=args.provider)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dataset, indent=2) + "\n", encoding="utf-8")
    print(f"Generated test data written to {args.output}")


if __name__ == "__main__":
    main()
