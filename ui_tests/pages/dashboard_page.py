"""Page Object for the SauceDemo inventory/dashboard and cart workflow."""

from __future__ import annotations

from selenium.webdriver.common.by import By

from ui_tests.pages.base_page import BasePage, Locator


class DashboardPage(BasePage):
    """Encapsulates inventory, cart, and logout actions."""

    HEADER_TITLE: Locator = (By.CSS_SELECTOR, ".title")
    INVENTORY_ITEMS: Locator = (By.CSS_SELECTOR, ".inventory_item")
    ADD_BACKPACK_BTN: Locator = (By.ID, "add-to-cart-sauce-labs-backpack")
    CART_BADGE: Locator = (By.CSS_SELECTOR, ".shopping_cart_badge")
    CART_LINK: Locator = (By.CSS_SELECTOR, ".shopping_cart_link")
    CART_ITEM_NAMES: Locator = (By.CSS_SELECTOR, ".cart_item .inventory_item_name")
    MENU_BUTTON: Locator = (By.ID, "react-burger-menu-btn")
    LOGOUT_LINK: Locator = (By.ID, "logout_sidebar_link")

    def is_loaded(self) -> bool:
        """Return True when the Products header is visible."""
        return self.is_visible(self.HEADER_TITLE)

    def get_header_title(self) -> str:
        """Return the page title text (expected 'Products')."""
        return self.get_text(self.HEADER_TITLE)

    def get_inventory_count(self) -> int:
        """Return the number of inventory items rendered."""
        self.find_visible(self.INVENTORY_ITEMS)
        return len(self.driver.find_elements(*self.INVENTORY_ITEMS))

    def add_backpack_to_cart(self) -> None:
        """Add Sauce Labs Backpack to the shopping cart."""
        self.click(self.ADD_BACKPACK_BTN)

    def get_cart_count(self) -> int:
        """Return the numeric badge count on the shopping cart."""
        return int(self.get_text(self.CART_BADGE))

    def open_cart(self) -> None:
        """Navigate to the shopping cart page."""
        self.click(self.CART_LINK)

    def get_cart_item_names(self) -> list[str]:
        """Return product names currently listed in the cart."""
        self.find_visible(self.CART_ITEM_NAMES)
        return [el.text for el in self.driver.find_elements(*self.CART_ITEM_NAMES)]

    def logout(self) -> None:
        """Open the sidebar menu and click Logout."""
        self.click(self.MENU_BUTTON)
        self.click(self.LOGOUT_LINK)
