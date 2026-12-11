"""Base Page Object with explicit waits and common Selenium interactions."""

from __future__ import annotations

from typing import Tuple

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

Locator = Tuple[str, str]


class BasePage:
    """Base class for all Page Objects."""

    def __init__(self, driver: WebDriver, base_url: str, timeout: int = 10) -> None:
        self.driver = driver
        self.base_url = base_url.rstrip("/")
        self.wait = WebDriverWait(driver, timeout)

    def navigate(self, path: str = "") -> None:
        """Navigate to base_url + path."""
        target = f"{self.base_url}/{path.lstrip('/')}" if path else self.base_url
        self.driver.get(target)

    def find_visible(self, locator: Locator) -> WebElement:
        """Wait until element is visible and return it."""
        return self.wait.until(EC.visibility_of_element_located(locator))

    def find_clickable(self, locator: Locator) -> WebElement:
        """Wait until element is clickable and return it."""
        return self.wait.until(EC.element_to_be_clickable(locator))

    def click(self, locator: Locator) -> None:
        """Wait for element to be clickable and click it."""
        self.find_clickable(locator).click()

    def type_text(self, locator: Locator, text: str, clear_first: bool = True) -> None:
        """Wait for input element, optionally clear it, and type text."""
        element = self.find_visible(locator)
        if clear_first:
            element.clear()
        if text:
            element.send_keys(text)

    def get_text(self, locator: Locator) -> str:
        """Return visible text of an element."""
        return self.find_visible(locator).text

    def is_visible(self, locator: Locator) -> bool:
        """Return True if element becomes visible within timeout, else False."""
        try:
            self.find_visible(locator)
            return True
        except TimeoutException:
            return False

    @property
    def current_url(self) -> str:
        """Return current browser URL."""
        return self.driver.current_url
