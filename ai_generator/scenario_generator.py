"""Generate structured QA test scenarios from API specs or user stories using GenAI."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config" / "config.yaml"
ENV_PATH = ROOT_DIR / "config" / ".env"


def _load_settings() -> dict[str, Any]:
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH)
    else:
        load_dotenv()
    with CONFIG_PATH.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _strip_code_fences(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def _call_llm(prompt: str, provider: str, cfg: dict[str, Any]) -> str:
    ai_cfg = cfg.get("ai", {})
    api_key = os.getenv("GENAI_API_KEY") or os.getenv("OPENAI_API_KEY")

    if provider == "gemini" and api_key and not api_key.startswith("your_"):
        from google import genai  # type: ignore[import-untyped]

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=ai_cfg.get("model_gemini", "gemini-2.5-flash"),
            contents=prompt,
        )
        return response.text or ""

    if provider == "openai" and api_key and not api_key.startswith("your_"):
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        completion = client.chat.completions.create(
            model=ai_cfg.get("model_openai", "gpt-4o-mini"),
            temperature=ai_cfg.get("temperature", 0.2),
            messages=[
                {"role": "system", "content": "You are a senior QA engineer. Output valid JSON only."},
                {"role": "user", "content": prompt},
            ],
        )
        return completion.choices[0].message.content or ""

    return ""


def generate_scenarios(spec: str, provider: str | None = None) -> dict[str, Any]:
    """Generate positive, negative, and boundary test scenarios for a given spec."""
    cfg = _load_settings()
    selected_provider = provider or cfg.get("ai", {}).get("provider", "mock")

    prompt = (
        "Given the following API endpoint or user story, generate a JSON object with keys "
        "'spec', 'positive_scenarios', 'negative_scenarios', and 'boundary_scenarios'. "
        "Each scenario item must have 'id', 'title', 'preconditions', 'steps', and 'expected_result'.\n\n"
        f"Specification:\n{spec}\n\nReturn ONLY valid JSON."
    )

    raw = _call_llm(prompt, selected_provider, cfg)
    if raw:
        try:
            return json.loads(_strip_code_fences(raw))
        except json.JSONDecodeError:
            pass

    return {
        "spec": spec,
        "provider": "deterministic-fallback",
        "positive_scenarios": [
            {
                "id": "SCEN_POS_01",
                "title": "Happy path with valid required fields",
                "preconditions": "Target service is reachable",
                "steps": ["Send valid request payload", "Inspect response status and body"],
                "expected_result": "HTTP 200/201 with schema-compliant JSON response",
            }
        ],
        "negative_scenarios": [
            {
                "id": "SCEN_NEG_01",
                "title": "Missing required field returns validation error",
                "preconditions": "Target service is reachable",
                "steps": ["Omit required field from payload", "Send request"],
                "expected_result": "HTTP 400 Bad Request (or handled gracefully without 5xx)",
            },
            {
                "id": "SCEN_NEG_02",
                "title": "Unauthorized request rejected",
                "preconditions": "Protected endpoint requires auth token",
                "steps": ["Send request without Authorization header"],
                "expected_result": "HTTP 401 Unauthorized",
            },
        ],
        "boundary_scenarios": [
            {
                "id": "SCEN_BND_01",
                "title": "Empty string and max-length string boundary inputs",
                "preconditions": "Target service is reachable",
                "steps": ["Submit empty string '' and 256-char string"],
                "expected_result": "No 500 Internal Server Error; input validated cleanly",
            },
            {
                "id": "SCEN_BND_02",
                "title": "Numeric extremes (0, -1, 150) and special characters",
                "preconditions": "Target service is reachable",
                "steps": ["Submit age=0, age=-1, age=150, and XSS/SQL metacharacters"],
                "expected_result": "Input sanitized or rejected with 400",
            },
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate QA test scenarios using GenAI.")
    parser.add_argument(
        "--spec",
        default="POST /users with name (string), username (string), email (email), age (int 1-120)",
        help="API endpoint schema or user story",
    )
    parser.add_argument("--provider", choices=["gemini", "openai", "mock"], default=None)
    parser.add_argument("--output", type=Path, default=None, help="Optional JSON output path")
    args = parser.parse_args()

    result = generate_scenarios(args.spec, provider=args.provider)
    formatted = json.dumps(result, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(formatted + "\n", encoding="utf-8")
        print(f"Scenarios saved to {args.output}")
    else:
        print(formatted)


if __name__ == "__main__":
    main()
