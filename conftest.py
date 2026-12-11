"""Shared Pytest fixtures, configuration loading, and failure screenshot hooks."""

from __future__ import annotations

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Generator

import pytest
import yaml
from dotenv import load_dotenv
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.remote.webdriver import WebDriver

from api_tests.client import APIClient

ROOT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = ROOT_DIR / "config" / "config.yaml"
ENV_PATH = ROOT_DIR / "config" / ".env"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("qa_framework")


def load_app_config() -> dict[str, Any]:
    """Load YAML configuration and apply environment variable overrides."""
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH)
    else:
        load_dotenv()

    with CONFIG_PATH.open("r", encoding="utf-8") as fh:
        cfg: dict[str, Any] = yaml.safe_load(fh)

    if os.getenv("API_BASE_URL"):
        cfg["api"]["base_url"] = os.environ["API_BASE_URL"]
    if os.getenv("UI_BASE_URL"):
        cfg["ui"]["base_url"] = os.environ["UI_BASE_URL"]
    if os.getenv("HEADLESS"):
        cfg["ui"]["headless"] = os.environ["HEADLESS"].lower() in {"1", "true", "yes"}
    return cfg


@pytest.fixture(scope="session")
def app_config() -> dict[str, Any]:
    """Session-scoped configuration dictionary."""
    return load_app_config()


@pytest.fixture(scope="session")
def api_client(app_config: dict[str, Any]) -> Generator[APIClient, None, None]:
    """Session-scoped REST API client."""
    api_cfg = app_config["api"]
    client = APIClient(
        base_url=api_cfg["base_url"],
        timeout=api_cfg.get("timeout_seconds", 10),
        headers=api_cfg.get("headers"),
        auth_token=os.getenv("API_AUTH_TOKEN") or None,
    )
    yield client
    client.close()


@pytest.fixture(scope="function")
def driver(app_config: dict[str, Any], request: pytest.FixtureRequest) -> Generator[WebDriver, None, None]:
    """Function-scoped Selenium Chrome WebDriver with failure screenshot capture."""
    ui_cfg = app_config["ui"]
    options = ChromeOptions()
    if ui_cfg.get("headless", True):
        options.add_argument("--headless=new")
    options.add_argument(f"--window-size={ui_cfg.get('window_size', '1920,1080')}")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    try:
        web_driver = webdriver.Chrome(options=options)
    except WebDriverException as exc:
        pytest.skip(f"Chrome WebDriver unavailable in this environment: {exc}")
        return

    web_driver.implicitly_wait(ui_cfg.get("implicit_wait_seconds", 5))
    request.node._driver = web_driver  # type: ignore[attr-defined]
    yield web_driver
    web_driver.quit()


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[Any]) -> Generator[None, Any, None]:
    """Capture a screenshot into reports/ when a UI test fails."""
    outcome = yield
    report = outcome.get_result()

    if report.when == "call" and report.failed:
        web_driver: WebDriver | None = getattr(item, "_driver", None)
        if web_driver is not None:
            reports_dir = ROOT_DIR / "reports"
            reports_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = item.name.replace("/", "_").replace(" ", "_")
            screenshot_path = reports_dir / f"FAIL_{safe_name}_{timestamp}.png"
            try:
                web_driver.save_screenshot(str(screenshot_path))
                logger.error("Saved failure screenshot: %s", screenshot_path)
            except WebDriverException as exc:
                logger.warning("Could not save failure screenshot: %s", exc)
