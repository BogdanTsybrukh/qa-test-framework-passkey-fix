"""Authentication helper service for UI login and token extraction."""

import allure
from playwright.sync_api import BrowserContext, Cookie, Page

from qa_test_framework.pages.login_page import LoginPage
from qa_test_framework.utils.config import Config


class AuthenticationService:
    """Service class for handling UI login and token extraction."""

    def __init__(self, page: Page, context: BrowserContext, config: Config) -> None:
        """Initialize authentication service.

        Args:
            page: Playwright page instance
            context: Playwright browser context
            config: Configuration instance
        """
        self.page = page
        self.context = context
        self.config = config
        self.login_page = LoginPage(page)

    @allure.step("Perform complete UI login")
    def login(self) -> None:
        """Perform complete UI login flow using the existing user login method."""
        # Use the existing user login method which should work for most cases
        self.login_existing_with_okta(self.config.USERNAME, self.config.PASSWORD)

        # Additional wait for the application to fully load and set cookies
        print("Waiting for application to fully load and set authentication cookies...")
        self.page.wait_for_timeout(3000)  # Wait 3 seconds for cookies to be set

        # Wait for specific URL pattern that indicates full login
        try:
            self.page.wait_for_url("**/main/**", timeout=10000)
            print("Successfully reached main application area")
        except:
            print("Warning: Did not reach expected main URL, continuing...")

        current_url = self.page.url
        print(f"Login completed, final URL: {current_url}")

        allure.attach(
            current_url,
            name="Final URL After Login",
            attachment_type=allure.attachment_type.TEXT,
        )

    @allure.step("Extract authentication tokens from cookies")
    def extract_tokens(
        self, token_names: list[str], required_names: list[str] | None = None
    ) -> dict[str, str]:
        """Extract specified tokens from browser cookies.

        Args:
            token_names: List of cookie names to extract
            required_names: Subset that must be present. If None, all token_names required.
                Use when some cookies (e.g. userIdentitySecret) may be absent post 2.7.

        Returns:
            Dictionary mapping token names to their values

        Raises:
            AssertionError: If any required tokens are missing
        """
        if required_names is None:
            required_names = token_names
        cookies = self.context.cookies()
        extracted_tokens = {}
        missing_tokens = []

        # Debug: Print all available cookies
        print(f"DEBUG: Found {len(cookies)} total cookies:")
        for i, cookie in enumerate(cookies):
            print(f"  [{i + 1}] {cookie['name']} = {cookie['value'][:50]}...")

        for token_name in token_names:
            token_value = self._find_cookie_value(cookies, token_name)
            if token_value:
                extracted_tokens[token_name] = token_value
                print(f"Found {token_name}: {len(token_value)} chars")
            else:
                missing_tokens.append(token_name)
                print(f"Missing {token_name}")

        # If tokens are missing, wait a bit more and try again
        if missing_tokens:
            print("Some tokens missing, waiting additional 5 seconds and retrying...")
            self.page.wait_for_timeout(5000)

            # Get fresh cookies
            cookies = self.context.cookies()
            print(f"DEBUG: After additional wait, found {len(cookies)} total cookies:")
            for i, cookie in enumerate(cookies):
                print(f"  [{i + 1}] {cookie['name']} = {cookie['value'][:50]}...")

            # Retry extraction
            extracted_tokens = {}
            missing_tokens = []
            for token_name in token_names:
                token_value = self._find_cookie_value(cookies, token_name)
                if token_value:
                    extracted_tokens[token_name] = token_value
                    print(f"Found {token_name}: {len(token_value)} chars")
                else:
                    missing_tokens.append(token_name)

        # Validate only required tokens (optional ones may be missing)
        missing_required = [n for n in missing_tokens if n in required_names]
        assert not missing_required, f"Missing required tokens: {', '.join(missing_required)}"

        # Log to Allure
        token_summary = "\n".join([f"{name}: {value[:50]}..." for name, value in extracted_tokens.items()])
        allure.attach(
            token_summary,
            name="Extracted Tokens",
            attachment_type=allure.attachment_type.TEXT,
        )

        return extracted_tokens

    def extract_opaque_api_tokens(self) -> dict[str, str]:
        """Extract the standard Opaque API tokens.

        sessionTokenCookie and refreshTokenCookie are required. userIdentitySecret is
        optional (removed from client post 2.7; MP is backwards compatible).

        Returns:
            Dictionary with sessionTokenCookie, refreshTokenCookie, optionally userIdentitySecret
        """
        token_names = ["sessionTokenCookie", "refreshTokenCookie", "userIdentitySecret"]
        required_names = ["sessionTokenCookie", "refreshTokenCookie"]
        return self.extract_tokens(token_names, required_names=required_names)

    @allure.step("Perform login and extract tokens")
    def login_and_extract_tokens(
        self, token_names: list[str], required_names: list[str] | None = None
    ) -> dict[str, str]:
        """Perform complete login flow and extract specified tokens.

        Args:
            token_names: List of cookie names to extract
            required_names: Subset that must be present. If None, all token_names required.

        Returns:
            Dictionary mapping token names to their values
        """
        self.login()
        return self.extract_tokens(token_names, required_names=required_names)

    def login_and_extract_opaque_tokens(self) -> dict[str, str]:
        """Perform login and extract standard Opaque API tokens.

        sessionTokenCookie and refreshTokenCookie are required. userIdentitySecret is
        optional (removed from client post 2.7).

        Returns:
            Dictionary with sessionTokenCookie, refreshTokenCookie, optionally userIdentitySecret
        """
        token_names = ["sessionTokenCookie", "refreshTokenCookie", "userIdentitySecret"]
        required_names = ["sessionTokenCookie", "refreshTokenCookie"]
        return self.login_and_extract_tokens(token_names, required_names=required_names)

    def _find_cookie_value(self, cookies: list[Cookie], cookie_name: str) -> str:
        """Find cookie value by name.

        Args:
            cookies: List of cookies from browser context
            cookie_name: Name of the cookie to find

        Returns:
            Cookie value if found, empty string otherwise
        """
        for cookie in cookies:
            if cookie["name"] == cookie_name:
                return cookie["value"]
        return ""

    @allure.step("Perform Okta login with email: {email}")
    def login_fresh_with_okta(self, email: str, password: str) -> None:
        """
        Performs the login flow specifically for an Okta user using the new two-step process.

        Args:
            email: The user's email address.
            password: The user's password.
            expect_failure: If True, the method will not wait for a successful redirect.
        """
        (
            self.login_page.goto()
            .click_login_to_opaque()
            .fill_email(email)
            .click_continue()
            .fill_okta_username(email)
            .click_next()
            .fill_password(password)
            .click_verify()
        )

    @allure.step("Perform returning Okta user login with email: {email}")
    def login_existing_with_okta(self, email: str, password: str, passkey: str | None = None) -> None:
        """
        Performs the streamlined login flow for a returning Okta user using the adaptive two-step process.

        Args:
            email: The user's email address.
            password: The user's password.
            passkey: Optional passkey for the user. Defaults to configured PASSKEY.
        """
        # Use the robust login method from LoginPage that handles both old and new flows
        resolved_passkey = passkey or self.config.PASSKEY
        self.login_page.login(
            email=email,
            username=email,  # Use email as username for compatibility
            password=password,
            passkey=resolved_passkey,
        )

        # Wait for final redirect
        self.login_page.wait_for_redirect()

    @allure.step("Extract tokens from browser context")
    def extract_tokens_from_context(self, context: BrowserContext) -> dict[str, str]:
        """Extract authentication tokens from a specific browser context.

        Args:
            context: Browser context to extract tokens from

        Returns:
            Dictionary with sessionTokenCookie, refreshTokenCookie, optionally userIdentitySecret
        """
        cookies = context.cookies()
        token_names = ["sessionTokenCookie", "refreshTokenCookie", "userIdentitySecret"]
        extracted_tokens = {}

        for token_name in token_names:
            token_value = self._find_cookie_value(cookies, token_name)
            if token_value:
                extracted_tokens[token_name] = token_value
                print(f"Found {token_name}: {len(token_value)} chars")
            else:
                print(f"Missing {token_name}")

        return extracted_tokens
