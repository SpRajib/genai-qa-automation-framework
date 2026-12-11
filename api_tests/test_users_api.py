"""REST API tests for /users endpoint using APIClient and AI-generated data."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from api_tests.client import APIClient

DATA_FILE = Path(__file__).resolve().parent.parent / "test_data" / "generated_data.json"

USER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["id", "name", "username", "email"],
    "properties": {
        "id": {"type": "integer"},
        "name": {"type": "string"},
        "username": {"type": "string"},
        "email": {"type": "string"},
    },
}


def _load_generated_data() -> dict[str, Any]:
    with DATA_FILE.open("r", encoding="utf-8") as fh:
        return json.load(fh)


_TEST_DATA = _load_generated_data()
_POSITIVE_CASES = _TEST_DATA.get("positive_cases", [])
_BOUNDARY_AND_NEGATIVE_CASES = (
    _TEST_DATA.get("negative_cases", []) + _TEST_DATA.get("boundary_cases", [])
)


@pytest.mark.api
@pytest.mark.functional
def test_list_users_returns_200_and_valid_schema(api_client: APIClient) -> None:
    """GET /users returns HTTP 200 and a non-empty list matching USER_SCHEMA."""
    response = api_client.get("/users")
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    assert len(body) > 0
    api_client.assert_schema(body[0], USER_SCHEMA)


@pytest.mark.api
@pytest.mark.functional
def test_get_single_user_returns_200(api_client: APIClient) -> None:
    """GET /users/1 returns HTTP 200 and expected user ID."""
    response = api_client.get("/users/1")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == 1
    api_client.assert_schema(body, USER_SCHEMA)


@pytest.mark.api
@pytest.mark.functional
@pytest.mark.parametrize(
    "case",
    _POSITIVE_CASES,
    ids=[c["case_id"] for c in _POSITIVE_CASES],
)
def test_create_user_positive_ai_cases(api_client: APIClient, case: dict[str, Any]) -> None:
    """POST /users with AI-generated positive payloads returns HTTP 201."""
    response = api_client.post("/users", json=case["payload"])
    assert response.status_code == case.get("expected_status", 201)
    body = response.json()
    assert "id" in body
    assert body["name"] == case["payload"]["name"]
    assert body["email"] == case["payload"]["email"]


@pytest.mark.api
@pytest.mark.functional
def test_update_user_returns_200(api_client: APIClient) -> None:
    """PUT /users/1 updates user fields and returns HTTP 200."""
    payload = {
        "id": 1,
        "name": "Grace Hopper",
        "username": "ghopper",
        "email": "grace.hopper@example.com",
    }
    response = api_client.put("/users/1", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == payload["name"]
    assert body["email"] == payload["email"]


@pytest.mark.api
@pytest.mark.functional
def test_delete_user_returns_200(api_client: APIClient) -> None:
    """DELETE /users/1 returns HTTP 200."""
    response = api_client.delete("/users/1")
    assert response.status_code == 200


@pytest.mark.api
@pytest.mark.regression
def test_users_response_time_within_sla(
    api_client: APIClient,
    app_config: dict[str, Any],
) -> None:
    """GET /users completes within the configured max_response_time_ms SLA."""
    max_ms = app_config["api"]["max_response_time_ms"]
    response = api_client.get("/users")
    assert response.status_code == 200
    elapsed = api_client.elapsed_ms(response)
    assert elapsed <= max_ms, f"Response took {elapsed:.1f}ms, exceeding SLA {max_ms}ms"


@pytest.mark.api
@pytest.mark.regression
def test_user_lifecycle_crud_flow(api_client: APIClient) -> None:
    """End-to-end regression flow: Create -> Read -> Update -> Delete."""
    create_resp = api_client.post(
        "/users",
        json={"name": "Alan Turing", "username": "aturing", "email": "alan@example.com"},
    )
    assert create_resp.status_code == 201
    assert create_resp.json()["name"] == "Alan Turing"

    get_resp = api_client.get("/users/1")
    assert get_resp.status_code == 200

    patch_resp = api_client.patch("/users/1", json={"name": "Alan M. Turing"})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["name"] == "Alan M. Turing"

    delete_resp = api_client.delete("/users/1")
    assert delete_resp.status_code == 200


@pytest.mark.api
@pytest.mark.boundary
def test_get_nonexistent_user_returns_404(api_client: APIClient) -> None:
    """GET /users/999999 returns HTTP 404 for unknown resource."""
    response = api_client.get("/users/999999")
    assert response.status_code == 404


@pytest.mark.api
@pytest.mark.boundary
@pytest.mark.parametrize(
    "case",
    _BOUNDARY_AND_NEGATIVE_CASES,
    ids=[c["case_id"] for c in _BOUNDARY_AND_NEGATIVE_CASES],
)
def test_create_user_boundary_and_negative_ai_cases(
    api_client: APIClient,
    app_config: dict[str, Any],
    case: dict[str, Any],
) -> None:
    """POST /users with AI-generated negative/boundary payloads handles edge cases cleanly."""
    response = api_client.post("/users", json=case["payload"])
    is_mock_target = "jsonplaceholder.typicode.com" in app_config["api"]["base_url"]
    expected = (
        case.get("expected_status_mock_api", 201)
        if is_mock_target
        else case.get("expected_status_strict_api", 400)
    )
    assert response.status_code == expected
    assert response.status_code < 500, "Server must not crash with 5xx on boundary input"
