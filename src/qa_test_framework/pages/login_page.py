"""Login page object model using Playwright."""

import allure
from playwright.sync_api import Page

from qa_test_framework.utils.config import Config


class LoginPage:
    """Page Object Model for the login page."""

    def __init__(self, page: Page) -> None:
        """Initialize login page.

        Args:
            page: Playwright page instance
        """
        self.page = page
        self.config = Config()

        # Selectors - Updated for new two-step login flow
        self.login_button_selector = 'button:has-text("Log in to Opaque")'
        self.email_input_selector = 'input[name="username"]'
        self.continue_button_selector = 'button[value="default"]:has-text("Continue")'

        # Updated selectors for new two-step Okta login
        self.okta_username_selector = 'input[name="identifier"]'
        self.okta_next_button_selector = 'input[type="submit"], button[type="submit"]'
        self.okta_password_selector = 'input[type="password"]'
        self.okta_signin_button_selector = (
            'input[type="submit"]:has-text("Sign In"), button[type="submit"]:has-text("Sign In")'  # New sign in button
        )

        # Legacy selectors (keeping for backward compatibility)
        self.password_input_selector = 'input[name="credentials.passcode"]'
        self.verify_button_selector = 'input[type="submit"], button[type="submit"]'
        self.okta_next_value_selector = 'input.button.button-primary[type="submit"][value="Next"][data-type="save"]'

        # Passkey and final steps
        self.passkey_input_selector = 'input[data-testid="passkey-input"]'
        self.confirm_passkey_input_selector = 'input[data-testid="confirm-passkey-input"]'
        self.continue_to_opaque_button_selector = 'button[aria-label="Continue to Opaque"]'
        self.yes_button_selector = 'button[aria-label="Yes"]'
        self.start_button_selector = '[data-testid="start"]'

    @allure.step("Navigate to login page")
    def goto(self) -> LoginPage:
        """Navigate to the login page.

        Returns:
            Self for method chaining
        """
        login_url = self.config.get_login_url()
        allure.attach(login_url, name="Login URL", attachment_type=allure.attachment_type.TEXT)

        self.page.goto(login_url)
        self.page.wait_for_load_state("networkidle")

        return self

    @allure.step("Click 'Log in to Opaque' button")
    def click_login_to_opaque(self) -> LoginPage:
        """Click the 'Log in to Opaque' button.

        Returns:
            Self for method chaining
        """
        self.page.wait_for_selector(self.login_button_selector, timeout=self.config.TIMEOUT)
        self.page.click(self.login_button_selector)
        self.page.wait_for_load_state("networkidle")

        return self

    @allure.step("Fill email: {email}")
    def fill_email(self, email: str) -> LoginPage:
        """Fill the email input field.

        Args:
            email: Email address to fill

        Returns:
            Self for method chaining
        """
        self.page.wait_for_selector(self.email_input_selector, timeout=self.config.TIMEOUT)
        self.page.fill(self.email_input_selector, email)

        return self

    @allure.step("Click Continue button")
    def click_continue(self) -> LoginPage:
        """Click the Continue button.

        Returns:
            Self for method chaining
        """
        self.page.click(self.continue_button_selector)
        self.page.wait_for_load_state("networkidle")

        return self

    @allure.step("Click Continue to Opaque button")
    def click_continue_to_opaque(self) -> LoginPage:
        """Click the Continue button.

        Returns:
            Self for method chaining
        """
        self.page.click(self.continue_to_opaque_button_selector)
        self.page.wait_for_load_state("networkidle")

        return self

    def _is_okta_next_present(self, timeout: int = 1000) -> bool:
        """Check quickly if the Okta Next button is present to decide which flow to run."""
        try:
            return self.page.locator(self.okta_next_value_selector).first.is_visible(timeout=timeout)
        except Exception:
            return False

    @allure.step("Click Yes button")
    def click_yes(self) -> LoginPage:
        """Click the Yes button.

        Returns:
            Self for method chaining
        """
        self.page.click(self.yes_button_selector)
        self.page.wait_for_load_state("networkidle")

        return self

    @allure.step("Fill Okta username: {username}")
    def fill_okta_username(self, username: str) -> LoginPage:
        """Fill the Okta username field.

        Args:
            username: Username to fill

        Returns:
            Self for method chaining
        """
        self.page.wait_for_selector(self.okta_username_selector, timeout=self.config.TIMEOUT)
        self.page.fill(self.okta_username_selector, username)

        return self

    @allure.step("Click Next button")
    def click_next(self) -> LoginPage:
        """Click the Next button.

        Returns:
            Self for method chaining
        """
        self.page.click(self.okta_next_button_selector)
        self.page.wait_for_load_state("networkidle")

        return self

    @allure.step("Fill password")
    def fill_password(self, password: str) -> LoginPage:
        """Fill the password field.

        Args:
            password: Password to fill

        Returns:
            Self for method chaining
        """
        self.page.wait_for_selector(self.okta_password_selector, timeout=self.config.TIMEOUT)
        self.page.fill(self.okta_password_selector, password)

        return self

    @allure.step("Click Sign In button")
    def click_sign_in(self) -> LoginPage:
        """Click the Sign In button.

        Returns:
            Self for method chaining
        """
        self.page.click(self.okta_signin_button_selector)
        self.page.wait_for_load_state("networkidle")

        return self

    @allure.step("Click Verify button")
    def click_verify(self) -> LoginPage:
        """Click the Verify button (legacy method for backward compatibility).

        Returns:
            Self for method chaining
        """
        self.page.click(self.verify_button_selector)
        self.page.wait_for_load_state("networkidle")

        return self

    @allure.step("Fill passkey")
    def fill_passkey(self, passkey: str) -> LoginPage:
        """Fill the passkey field.

        Args:
            passkey: Passkey to fill

        Returns:
            Self for method chaining
        """
        self.page.wait_for_selector(self.passkey_input_selector, timeout=self.config.TIMEOUT)
        self.page.fill(self.passkey_input_selector, passkey)

        return self

    @allure.step("Fill confirm passkey")
    def fill_confirm_passkey(self, passkey: str) -> LoginPage:
        """Fill the passkey field.

        Args:
            passkey: Passkey to fill

        Returns:
            Self for method chaining
        """
        self.page.wait_for_selector(self.confirm_passkey_input_selector, timeout=self.config.TIMEOUT)
        self.page.fill(self.confirm_passkey_input_selector, passkey)

        return self

    @allure.step("Click Start button")
    def click_start(self) -> LoginPage:
        """Click the Start button.

        Returns:
            Self for method chaining
        """
        self.page.click(self.start_button_selector)
        # Instead of waiting for networkidle (which may timeout with ongoing requests),
        # wait for the page to navigate away from the auth/login flow
        try:
            self.page.wait_for_function(
                "() => !window.location.href.includes('/login') && !window.location.href.includes('/auth')",
                timeout=30000,
            )
        except Exception:
            # Fallback: just wait for load state, not networkidle
            self.page.wait_for_load_state("domcontentloaded", timeout=10000)

        return self

    @allure.step("Perform complete login flow")
    def login(self, email: str, username: str, password: str, passkey: str) -> LoginPage:
        """Perform the complete login flow with the new two-step process.

        Args:
            email: Email address
            username: Okta username (may be same as email)
            password: Password
            passkey: Passkey

        Returns:
            Self for method chaining
        """
        self.goto()
        self.click_login_to_opaque()
        self.fill_email(email)
        self.click_continue()

        if self._is_okta_next_present(timeout=1000):
            self.fill_okta_username(username)
            self.click_next()
        else:
            with allure.step("Going with Auth0 login flow since an Auth0 user is being used"):
                pass

        self.page.fill(self.okta_password_selector, password)
        self.click_verify()
        # Passkey step removed (concept removed from client post 2.7)
        self.wait_for_redirect()
        return self

    @allure.step("Perform complete login flow")
    def login_fresh(self, email: str, password: str, passkey: str) -> LoginPage:
        """Perform the complete login flow with the new two-step process.

        Args:
            email: Email address
            username: Okta username (may be same as email)
            password: Password
            passkey: Passkey

        Returns:
            Self for method chaining
        """
        self.goto()
        self.click_login_to_opaque()
        self.fill_email(email)
        self.click_continue()
        self.page.fill(self.okta_password_selector, password)
        self.click_verify()
        # Passkey step removed (concept removed from client post 2.7)
        self.wait_for_redirect()
        return self

    @allure.step("Wait for successful login redirect")
    def wait_for_redirect(self, expected_url_pattern: str | None = None) -> LoginPage:
        """Wait for redirect after successful login.

        Args:
            expected_url_pattern: Expected URL pattern to wait for

        Returns:
            Self for method chaining
        """
        if expected_url_pattern:
            self.page.wait_for_url(expected_url_pattern, timeout=self.config.TIMEOUT)
        else:
            # Wait for any redirect away from login/auth pages
            self.page.wait_for_function(
                "() => !window.location.href.includes('/login') && !window.location.href.includes('/auth')",
                timeout=self.config.TIMEOUT,
            )

        current_url = self.page.url
        allure.attach(current_url, name="Final URL", attachment_type=allure.attachment_type.TEXT)

        return self

    @allure.step("Take screenshot")
    def take_screenshot(self, name: str = "screenshot") -> LoginPage:
        """Take a screenshot of the current page.

        Args:
            name: Name for the screenshot

        Returns:
            Self for method chaining
        """
        screenshot = self.page.screenshot()
        allure.attach(
            screenshot,
            name=name,
            attachment_type=allure.attachment_type.PNG,
        )

        return self
