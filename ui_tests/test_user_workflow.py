"""End-to-end Selenium Web UI tests using the Page Object Model."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from api_tests.client import APIClient
from ui_tests.pages.dashboard_page import DashboardPage
from ui_tests.pages.login_page import LoginPage

DATA_FILE = Path(__file__).resolve().parent.parent / "test_data" / "generated_data.json"


def _load_ui_login_cases() -> list[dict[str, Any]]:
    with DATA_FILE.open("r", encoding="utf-8") as fh:
        return json.load(fh).get("ui_login_cases", [])


_UI_LOGIN_CASES = _load_ui_login_cases()


@pytest.mark.ui
@pytest.mark.boundary
@pytest.mark.parametrize(
    "case",
    _UI_LOGIN_CASES,
    ids=[c["case_id"] for c in _UI_LOGIN_CASES],
)
def test_login_with_ai_generated_cases(
    driver: WebDriver,
    app_config: dict[str, Any],
    case: dict[str, Any],
) -> None:
    """Validate positive, negative, and boundary login scenarios from generated_data.json."""
    ui_cfg = app_config["ui"]
    login_page = LoginPage(driver, ui_cfg["base_url"], ui_cfg["explicit_wait_seconds"]).open()
    assert login_page.is_loaded()

    login_page.login(case["username"], case["password"])

    if case["should_succeed"]:
        dashboard = DashboardPage(driver, ui_cfg["base_url"], ui_cfg["explicit_wait_seconds"])
        assert dashboard.is_loaded()
        assert dashboard.get_header_title() == "Products"
    else:
        error_text = login_page.get_error_message()
        assert case["expected_error"] in error_text


@pytest.mark.ui
@pytest.mark.functional
@pytest.mark.regression
def test_end_to_end_login_add_to_cart_and_verify(
    driver: WebDriver,
    app_config: dict[str, Any],
) -> None:
    """E2E workflow: Login -> Verify inventory -> Add item -> Verify item in cart."""
    ui_cfg = app_config["ui"]
    login_page = LoginPage(driver, ui_cfg["base_url"], ui_cfg["explicit_wait_seconds"]).open()
    login_page.login("standard_user", "secret_sauce")

    dashboard = DashboardPage(driver, ui_cfg["base_url"], ui_cfg["explicit_wait_seconds"])
    assert dashboard.is_loaded()
    assert dashboard.get_inventory_count() == 6

    dashboard.add_backpack_to_cart()
    assert dashboard.get_cart_count() == 1

    dashboard.open_cart()
    assert "Sauce Labs Backpack" in dashboard.get_cart_item_names()


@pytest.mark.ui
@pytest.mark.regression
def test_login_and_logout_workflow(
    driver: WebDriver,
    app_config: dict[str, Any],
) -> None:
    """Verify user can log in and cleanly log out back to the login screen."""
    ui_cfg = app_config["ui"]
    login_page = LoginPage(driver, ui_cfg["base_url"], ui_cfg["explicit_wait_seconds"]).open()
    login_page.login("standard_user", "secret_sauce")

    dashboard = DashboardPage(driver, ui_cfg["base_url"], ui_cfg["explicit_wait_seconds"])
    assert dashboard.is_loaded()

    dashboard.logout()
    assert login_page.is_loaded()


@pytest.mark.ui
@pytest.mark.api
@pytest.mark.regression
def test_ui_and_api_cross_verification(
    driver: WebDriver,
    api_client: APIClient,
    app_config: dict[str, Any],
) -> None:
    """Combined UI + API regression check: authenticate in UI and validate API user contract."""
    ui_cfg = app_config["ui"]
    login_page = LoginPage(driver, ui_cfg["base_url"], ui_cfg["explicit_wait_seconds"]).open()
    login_page.login("standard_user", "secret_sauce")

    dashboard = DashboardPage(driver, ui_cfg["base_url"], ui_cfg["explicit_wait_seconds"])
    assert dashboard.is_loaded()

    api_response = api_client.get("/users/1")
    assert api_response.status_code == 200
    assert api_response.json()["id"] == 1
