"""Reusable REST API client wrapper built on requests.Session."""

from __future__ import annotations

import logging
from typing import Any, Optional
from urllib.parse import urljoin

import requests
from jsonschema import validate

logger = logging.getLogger(__name__)


class APIClient:
    """Wrapper around requests.Session with base URL, auth, and timing support."""

    def __init__(
        self,
        base_url: str,
        timeout: int = 10,
        headers: Optional[dict[str, str]] = None,
        auth_token: Optional[str] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/") + "/"
        self.timeout = timeout
        self.session = requests.Session()
        if headers:
            self.session.headers.update(headers)
        if auth_token:
            self.set_auth_token(auth_token)

    def set_auth_token(self, token: str, scheme: str = "Bearer") -> None:
        """Attach an authorization token to all subsequent requests."""
        self.session.headers["Authorization"] = f"{scheme} {token}".strip()

    def clear_auth_token(self) -> None:
        """Remove authorization header from the session."""
        self.session.headers.pop("Authorization", None)

    def _build_url(self, endpoint: str) -> str:
        return urljoin(self.base_url, endpoint.lstrip("/"))

    def request(
        self,
        method: str,
        endpoint: str,
        **kwargs: Any,
    ) -> requests.Response:
        """Execute an HTTP request and log method, URL, status, and latency."""
        url = self._build_url(endpoint)
        kwargs.setdefault("timeout", self.timeout)
        response = self.session.request(method=method.upper(), url=url, **kwargs)
        elapsed_ms = response.elapsed.total_seconds() * 1000
        logger.info(
            "%s %s -> %s (%.1f ms)",
            method.upper(),
            url,
            response.status_code,
            elapsed_ms,
        )
        return response

    def get(self, endpoint: str, params: Optional[dict[str, Any]] = None, **kwargs: Any) -> requests.Response:
        """Send a GET request."""
        return self.request("GET", endpoint, params=params, **kwargs)

    def post(self, endpoint: str, json: Optional[Any] = None, **kwargs: Any) -> requests.Response:
        """Send a POST request with JSON payload."""
        return self.request("POST", endpoint, json=json, **kwargs)

    def put(self, endpoint: str, json: Optional[Any] = None, **kwargs: Any) -> requests.Response:
        """Send a PUT request with JSON payload."""
        return self.request("PUT", endpoint, json=json, **kwargs)

    def patch(self, endpoint: str, json: Optional[Any] = None, **kwargs: Any) -> requests.Response:
        """Send a PATCH request with JSON payload."""
        return self.request("PATCH", endpoint, json=json, **kwargs)

    def delete(self, endpoint: str, **kwargs: Any) -> requests.Response:
        """Send a DELETE request."""
        return self.request("DELETE", endpoint, **kwargs)

    @staticmethod
    def elapsed_ms(response: requests.Response) -> float:
        """Return response elapsed time in milliseconds."""
        return response.elapsed.total_seconds() * 1000

    @staticmethod
    def assert_schema(payload: Any, schema: dict[str, Any]) -> None:
        """Validate a JSON payload against a JSON Schema definition."""
        validate(instance=payload, schema=schema)

    def close(self) -> None:
        """Close the underlying requests session."""
        self.session.close()
