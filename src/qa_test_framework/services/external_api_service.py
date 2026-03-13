"""Service for interacting with external APIs like Okta and Auth0."""

from datetime import datetime
from typing import Any

import allure
import requests

from qa_test_framework.utils.config import Config


class ExternalAPIService:
    """Handles API requests to external services."""

    def __init__(self, config: Config) -> None:
        self.session = requests.Session()
        self.config = config
        self._auth0_token: str | None = None
        self._auth0_token_expires_at: datetime | None = None

    @allure.step("External API Request: {method} {url}")
    def make_request(
        self,
        method: str,
        url: str,
        headers: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> requests.Response:
        """
        Makes a request to an external API.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE).
            url: The full URL of the endpoint.
            headers: Request headers.
            json: JSON payload for POST/PUT requests.
            params: URL parameters for GET requests.

        Returns:
            The response from the API.
        """
        allure.attach(f"{method} {url}", name="Request URL", attachment_type=allure.attachment_type.TEXT)
        if headers:
            # Mask sensitive parts of headers for logging
            log_headers = headers.copy()
            if "Authorization" in log_headers:
                auth_val = log_headers["Authorization"]
                log_headers["Authorization"] = f"{auth_val[:15]}..." if len(auth_val) > 15 else auth_val
            allure.attach(str(log_headers), name="Request Headers", attachment_type=allure.attachment_type.JSON)
        if json:
            allure.attach(str(json), name="Request Body", attachment_type=allure.attachment_type.JSON)
        if params:
            allure.attach(str(params), name="Query Parameters", attachment_type=allure.attachment_type.JSON)

        response = self.session.request(method, url, headers=headers, json=json, params=params)

        # Limit response attachment size to avoid overly large reports
        response_text = response.text[:1000] if response.text else ""

        try:
            response.raise_for_status()
            allure.attach(
                f"Status: {response.status_code}\nResponse: {response_text}",
                name="API Response (Success)",
                attachment_type=allure.attachment_type.TEXT,
            )
        except requests.HTTPError as e:
            allure.attach(
                f"Status: {response.status_code}\nError: {e}\nResponse: {response_text}",
                name="API Response (Error)",
                attachment_type=allure.attachment_type.TEXT,
            )
            # Re-raise the exception after logging to ensure the test fails correctly
            raise

        return response

    def close(self) -> None:
        """Close the session."""
        self.session.close()
