"""Opaque API helper service for authenticated requests."""

from typing import Any, cast

import allure
import requests

from qa_test_framework.utils.config import Config


class OpaqueAPIService:
    """Service class for making authenticated requests to Opaque API."""

    def __init__(self, base_url: str | None = None) -> None:
        """Initialize API service.

        Args:
            base_url: Base URL for the Opaque API. If None, uses Config.get_opaque_rest_url().
        """
        if base_url is None:
            base_url = Config.get_opaque_rest_url()

        self.base_url = base_url.rstrip("/")

    @allure.step("Make authenticated API request")
    def make_request(self, endpoint: str, tokens: dict[str, str], method: str = "GET", **kwargs: Any) -> requests.Response:
        """Make an authenticated request to the Opaque API.

        Args:
            endpoint: API endpoint path
            tokens: dictionary of authentication tokens
            method: HTTP method (GET, POST, etc.)
            **kwargs: Additional arguments for requests

        Returns:
            Response object
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        # Set up headers
        headers = kwargs.pop("headers", {})
        headers.update(
            {
                "Accept": "application/json",
                "User-Agent": "E2E-Test-Framework/1.0",
            },
        )

        timeout = kwargs.pop("timeout", 60 * 2)

        # Add Authorization header if sessionTokenCookie is available
        if "sessionTokenCookie" in tokens:
            headers["Authorization"] = f"Bearer {tokens['sessionTokenCookie']}"

        # Set up cookies using requests cookies parameter instead of Cookie header
        cookies = dict(tokens)

        print(f"Making {method} request to: {url}")
        print(f"Authorization header: Bearer {tokens.get('sessionTokenCookie', 'NOT_FOUND')[:50]}...")
        print(f"Cookies: {list(cookies.keys())}")

        # Make the request with cookies parameter instead of Cookie header
        response = requests.request(method, url, headers=headers, cookies=cookies, timeout=timeout, **kwargs)

        print(f"Response status: {response.status_code}")

        # Log to Allure
        allure.attach(
            f"Method: {method}\nURL: {url}\n"
            f"Authorization: Bearer {tokens.get('sessionTokenCookie', 'NOT_FOUND')[:50]}...\n"
            f"Cookies: {cookies}\n"
            f"Status: {response.status_code}\nResponse: {response.text[:1000]}",
            name="API Request/Response",
            attachment_type=allure.attachment_type.TEXT,
        )

        return response

    @allure.step("Get API key")
    def get_api_key(self, tokens: dict[str, str]) -> str:
        """Get API key using authentication tokens.

        Args:
            tokens: dictionary of authentication tokens

        Returns:
            API key string

        Raises:
            AssertionError: If request fails or response is invalid
        """
        response = self.make_request("/auth/api-key", tokens)

        # Validate response
        assert response.status_code == 200, f"API request failed with status {response.status_code}: {response.text}"

        # Parse JSON response
        api_response = response.json()
        assert "apiKey" in api_response, "Response missing 'apiKey' field"

        api_key = cast("str", api_response["apiKey"])
        print(f"API key retrieved successfully: {len(api_key)} chars")

        return api_key
