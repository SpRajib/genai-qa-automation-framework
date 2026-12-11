"""Page Object for the SauceDemo login page."""

from __future__ import annotations

from selenium.webdriver.common.by import By

from ui_tests.pages.base_page import BasePage, Locator


class LoginPage(BasePage):
    """Encapsulates locators and actions for the login screen."""

    USERNAME_INPUT: Locator = (By.ID, "user-name")
    PASSWORD_INPUT: Locator = (By.ID, "password")
    LOGIN_BUTTON: Locator = (By.ID, "login-button")
    ERROR_BANNER: Locator = (By.CSS_SELECTOR, "[data-test='error']")

    def open(self) -> "LoginPage":
        """Open the login page."""
        self.navigate()
        return self

    def is_loaded(self) -> bool:
        """Verify login form is displayed."""
        return self.is_visible(self.LOGIN_BUTTON)

    def login(self, username: str, password: str) -> None:
        """Fill credentials and submit the login form."""
        self.type_text(self.USERNAME_INPUT, username)
        self.type_text(self.PASSWORD_INPUT, password)
        self.click(self.LOGIN_BUTTON)

    def get_error_message(self) -> str:
        """Return the displayed authentication error message."""
        return self.get_text(self.ERROR_BANNER)
