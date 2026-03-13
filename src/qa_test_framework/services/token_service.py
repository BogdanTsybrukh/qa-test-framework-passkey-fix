"""Token service for extracting and managing authentication tokens."""

import json
from typing import cast

import allure
from playwright.sync_api import BrowserContext, Page


class TokenService:
    """Service for handling token extraction and management."""

    @staticmethod
    @allure.step("Extract session token from browser context")
    def extract_token_from_cookies(context: BrowserContext) -> str | None:
        """Extract authentication token from browser cookies.

        Args:
            context: Playwright browser context

        Returns:
            Token string if found, None otherwise
        """
        cookies = context.cookies()

        # Look for specific token cookies
        token_cookie_names = ["sessionTokenCookie", "refreshTokenCookie", "userIdentitySecret"]

        for cookie in cookies:
            if cookie["name"] in token_cookie_names:
                allure.attach(
                    f"Found token in cookie: {cookie['name']}",
                    name="Token Cookie",
                    attachment_type=allure.attachment_type.TEXT,
                )
                return cookie["value"]

        return None

    @staticmethod
    @allure.step("Extract token from localStorage")
    def extract_token_from_local_storage(page: Page) -> str | None:
        """Extract authentication token from browser localStorage.

        Args:
            page: Playwright page instance

        Returns:
            Token string if found, None otherwise
        """
        try:
            storage_data = cast(
                "dict[str, str]",
                page.evaluate("""
                () => {
                    const storage = {};
                    for (let i = 0; i < localStorage.length; i++) {
                        const key = localStorage.key(i);
                        storage[key] = localStorage.getItem(key);
                    }
                    return storage;
                }
            """),
            )

            # Look for token-related keys
            token_keys = ["authToken", "accessToken", "sessionToken", "jwt", "bearerToken"]

            for key, value in storage_data.items():
                if any(token_key in key.lower() for token_key in token_keys) and value:
                    allure.attach(
                        f"Found token in localStorage: {key}",
                        name="LocalStorage Token",
                        attachment_type=allure.attachment_type.TEXT,
                    )
                    return value

            # Check for JSON objects containing tokens
            for value in storage_data.values():
                try:
                    parsed_value = cast("dict[str, str]", json.loads(value))
                    if isinstance(parsed_value, dict):
                        for token_key in token_keys:
                            if token_key in parsed_value:
                                return parsed_value[token_key]
                except json.JSONDecodeError, TypeError:
                    continue

        except Exception as e:
            allure.attach(
                f"Error extracting from localStorage: {e!s}",
                name="LocalStorage Error",
                attachment_type=allure.attachment_type.TEXT,
            )

        return None

    @staticmethod
    @allure.step("Extract token from network responses")
    def extract_token_from_responses(captured_responses: list[dict[str, str]]) -> str | None:
        """Extract authentication token from captured network responses.

        Args:
            captured_responses: List of captured HTTP responses

        Returns:
            Token string if found, None otherwise
        """
        for response_data in captured_responses:
            try:
                response_json = cast("dict[str,str]", json.loads(response_data["text"]))

                # Look for common token fields
                token_fields = ["access_token", "sessionToken", "authToken", "token", "jwt"]

                for field in token_fields:
                    if response_json.get(field):
                        allure.attach(
                            f"Found token in network response: {response_data['url']}",
                            name="Network Response Token",
                            attachment_type=allure.attachment_type.TEXT,
                        )
                        return response_json[field]

            except json.JSONDecodeError, KeyError, TypeError:
                continue

        return None

    @staticmethod
    @allure.step("Extract all available tokens")
    def extract_all_tokens(
        page: Page,
        context: BrowserContext,
        captured_responses: list[dict[str, str]],
    ) -> dict[str, str | None]:
        """Extract all available tokens from various sources.

        Args:
            page: Playwright page instance
            context: Playwright browser context
            captured_responses: List of captured HTTP responses

        Returns:
            Dictionary containing all found tokens
        """
        tokens = {
            "cookie_token": TokenService.extract_token_from_cookies(context),
            "localStorage_token": TokenService.extract_token_from_local_storage(page),
            "response_token": TokenService.extract_token_from_responses(captured_responses),
        }

        # Return the first non-None token as the primary token
        primary_token = next((token for token in tokens.values() if token), None)
        tokens["primary_token"] = primary_token

        return tokens
