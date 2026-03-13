"""API tests using authenticated requests."""

import json

import allure
import pytest
from playwright.sync_api import BrowserContext, Page

from qa_test_framework.services.authentication_service import AuthenticationService
from qa_test_framework.services.opaque_api_service import OpaqueAPIService
from qa_test_framework.utils.config import Config


@allure.epic("Authentication")
@allure.feature("Refresh Tokens")
@pytest.mark.regression
class TestRefreshTokens:
    """Test cases for extracting authentication tokens via UI login."""

    @allure.story("Login and Extract Tokens for API")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    def test_login_and_extract_tokens(self, page: Page, browser_context: BrowserContext, config: Config) -> None:
        """Test UI login flow, extract tokens from cookies, and make authenticated API call.

        Args:
            page: Playwright page instance
            browser_context: Browser context
            config: Configuration instance
        """

        # Initialize services
        auth_service = AuthenticationService(page, browser_context, config)
        api_service = OpaqueAPIService()

        with allure.step("Login and extract authentication tokens"):
            # Perform login and extract all required tokens in one step
            tokens = auth_service.login_and_extract_opaque_tokens()

        with allure.step("Get API key using extracted tokens"):
            # Use the tokens to get an API key
            api_key = api_service.get_api_key(tokens)

            allure.attach(
                json.dumps(
                    {
                        "sessionTokenCookie": tokens.get("sessionTokenCookie", "")[:50] + "...",
                        "refreshTokenCookie": tokens.get("refreshTokenCookie", ""),
                        "userIdentitySecret": tokens.get("userIdentitySecret", "")[:20] + "...",
                        "api_key_preview": api_key[:20] + "..." if api_key else "",
                    },
                    indent=2,
                ),
                name="Extracted Tokens and API Key",
                attachment_type=allure.attachment_type.JSON,
            )

    @allure.story("Multiple Device Token Isolation")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.regression
    def test_multiple_devices_different_refresh_tokens(self, browser_context: BrowserContext, config: Config) -> None:
        """Test that the same user gets different refresh tokens when logging in from different devices.

        Args:
            page: Playwright page instance
            browser_context: Browser context
            config: Configuration instance
        """

        device_tokens = {}
        device_user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",  # Windows Chrome
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",  # Mac Chrome
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",  # Linux Chrome
        ]

        for i, user_agent in enumerate(device_user_agents, 1):
            device_name = f"Device{i}"

            with allure.step(f"Login from {device_name} with User-Agent: {user_agent[:50]}..."):
                # Create new browser context with specific user agent
                browser = browser_context.browser
                assert browser is not None
                device_context = browser.new_context(user_agent=user_agent)
                device_page = device_context.new_page()

                try:
                    # Initialize services for this device
                    auth_service = AuthenticationService(device_page, device_context, config)

                    # Perform login for this device
                    tokens = auth_service.login_and_extract_opaque_tokens()

                    # Store tokens for this device
                    device_tokens[device_name] = {
                        "sessionTokenCookie": tokens.get("sessionTokenCookie", ""),
                        "refreshTokenCookie": tokens.get("refreshTokenCookie", ""),
                        "userIdentitySecret": tokens.get("userIdentitySecret", ""),
                        "user_agent": user_agent,
                    }

                    # Log to Allure
                    allure.attach(
                        f"Device: {device_name}\n"
                        f"User-Agent: {user_agent}\n"
                        f"sessionTokenCookie: {tokens.get('sessionTokenCookie', '')[:50]}...\n"
                        f"refreshTokenCookie: {tokens.get('refreshTokenCookie', '')}\n"
                        f"userIdentitySecret: {tokens.get('userIdentitySecret', '')[:50]}...",
                        name=f"{device_name} Tokens",
                        attachment_type=allure.attachment_type.TEXT,
                    )

                finally:
                    # Clean up device context
                    device_page.close()
                    device_context.close()

        with allure.step("Verify all devices have different refresh tokens"):
            # Extract refresh tokens for comparison
            refresh_tokens = []
            for tokens in device_tokens.values():
                refresh_token = tokens["refreshTokenCookie"]
                refresh_tokens.append(refresh_token)

            # Verify we have tokens from all devices
            assert len(refresh_tokens) == 3, f"Expected 3 refresh tokens, got {len(refresh_tokens)}"

            # Verify all refresh tokens are different
            unique_tokens = set(refresh_tokens)
            assert len(unique_tokens) == 3, f"Expected 3 unique refresh tokens, got {len(unique_tokens)} unique tokens"

            # Log comparison to Allure
            comparison_text = "\n".join(
                [
                    f"Device1: {device_tokens['Device1']['refreshTokenCookie']}",
                    f"Device2: {device_tokens['Device2']['refreshTokenCookie']}",
                    f"Device3: {device_tokens['Device3']['refreshTokenCookie']}",
                    f"\nUnique tokens: {len(unique_tokens)}/3",
                ],
            )

            allure.attach(
                comparison_text,
                name="Refresh Token Comparison",
                attachment_type=allure.attachment_type.TEXT,
            )

        with allure.step("Verify each device's tokens work independently"):
            api_service = OpaqueAPIService()

            for device_name, tokens in device_tokens.items():
                # Override User-Agent for API requests to match the device
                device_tokens_dict = {
                    "sessionTokenCookie": tokens["sessionTokenCookie"],
                    "refreshTokenCookie": tokens["refreshTokenCookie"],
                    "userIdentitySecret": tokens.get("userIdentitySecret", ""),
                }

                # Test that this device's tokens work
                response = api_service.make_request(
                    endpoint="v2.5/workspaces",
                    tokens=device_tokens_dict,
                    method="GET",
                    params={"inviteStatus": "invited"},
                    headers={"User-Agent": tokens["user_agent"]},
                )

                assert response.status_code == 200, f"{device_name} tokens failed: {response.status_code} - {response.text}"

        allure.attach(
            json.dumps(
                {
                    "device_count": len(device_tokens),
                    "unique_refresh_tokens": len(unique_tokens),
                },
                indent=2,
            ),
            name="Device Token Summary",
            attachment_type=allure.attachment_type.JSON,
        )

    @allure.story("Cookie Security Attributes")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.security
    def test_refresh_token_cookie_secure_attribute(self, page: Page, browser_context: BrowserContext, config: Config) -> None:
        """Test that refreshTokenCookie has the httpOnly attribute set to true.

        Args:
            page: Playwright page instance
            browser_context: Browser context
            config: Configuration instance
        """

        # Initialize services
        auth_service = AuthenticationService(page, browser_context, config)

        with allure.step("Login and extract tokens"):
            # Perform login to get cookies set
            auth_service.login_and_extract_opaque_tokens()

        with allure.step("Find refreshTokenCookie"):
            # Get all cookies with their full attributes
            all_cookies = browser_context.cookies()

            # Find the refresh token cookie specifically
            refresh_cookie = None
            for cookie in all_cookies:
                if cookie["name"] == "refreshTokenCookie":
                    refresh_cookie = cookie
                    break

            assert refresh_cookie is not None, "refreshTokenCookie not found in cookies"

            # Log to Allure
            allure.attach(
                f"Cookie: refreshTokenCookie\nHttpOnly: {refresh_cookie.get('httpOnly', False)}\nValue length: {len(refresh_cookie.get('value', ''))} chars",
                name="refreshTokenCookie Attributes",
                attachment_type=allure.attachment_type.TEXT,
            )

        with allure.step("Verify HttpOnly attribute on refreshTokenCookie"):
            # Verify the HttpOnly attribute is set (critical for XSS protection)
            is_http_only = refresh_cookie.get("httpOnly", False)
            assert is_http_only is True, (
                f"refreshTokenCookie must have HttpOnly attribute set to prevent XSS attacks, but httpOnly={is_http_only}"
            )

        allure.attach(
            json.dumps(
                {
                    "cookie_found": True,
                    "httpOnly": refresh_cookie.get("httpOnly", False),
                },
                indent=2,
            ),
            name="Refresh Cookie Verification",
            attachment_type=allure.attachment_type.JSON,
        )
