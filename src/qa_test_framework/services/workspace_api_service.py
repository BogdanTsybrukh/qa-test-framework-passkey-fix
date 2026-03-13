"""
Workspace API Service for managing Opaque workspaces and services through API calls.
"""

import builtins
import contextlib
import json
import os
import time
from dataclasses import dataclass
from typing import Any, cast

import allure
import requests
from playwright.sync_api import BrowserContext, Page

# Import existing authentication services
from qa_test_framework.services.authentication_service import AuthenticationService
from qa_test_framework.services.opaque_api_service import OpaqueAPIService
from qa_test_framework.utils.config import Config


@dataclass
class ServiceConfig:
    """Configuration for different service types."""

    name: str
    service_type: str
    configuration: dict[str, Any]


class WorkspaceApiService:
    """Service for managing Opaque workspaces and services via API calls."""

    # Default values (can be overridden by environment variables)
    DEFAULT_WORKSPACE_TYPE = "analytics"

    def __init__(self, tokens: dict[str, str] | None = None) -> None:
        """Initialize the Workspace API Service.

        Args:
            tokens: Dictionary containing authentication tokens (sessionTokenCookie, refreshTokenCookie, etc.)
                   Tokens are required for authentication.
        """
        self.base_url = Config.get_opaque_rest_url()

        # Get user email from environment variable
        self.user_email = os.getenv("USERNAME")

        # Get workspace type from environment or use default
        self.workspace_type = os.getenv("WORKSPACE_TYPE", self.DEFAULT_WORKSPACE_TYPE)

        # Remove trailing slash if present
        self.base_url = self.base_url.rstrip("/")

        # Since the get_opaque_rest_url() already contains the API version, use it directly
        self.api_base_url = self.base_url

        # Store authentication tokens
        self.tokens = tokens or {}

        # Initialize the Opaque API service for making authenticated requests
        self.api_service = OpaqueAPIService(self.base_url)

        # Require tokens for authentication
        if not self.tokens:
            msg = "Authentication tokens are required. Use create_with_ui_login() to obtain tokens through UI login."
            raise ValueError(msg)

    @classmethod
    def create_with_ui_login(cls, page: Page, context: BrowserContext, config: Config) -> WorkspaceApiService:
        """Create WorkspaceApiService by performing UI login to get tokens.

        Args:
            page: Playwright page instance
            context: Playwright browser context
            config: Configuration instance

        Returns:
            WorkspaceApiService instance with valid tokens
        """
        with allure.step("Perform UI login to get authentication tokens"):
            # Use existing authentication service to login and get tokens
            auth_service = AuthenticationService(page, context, config)
            tokens = auth_service.login_and_extract_opaque_tokens()

            allure.attach(
                f"Extracted tokens: {list(tokens.keys())}",
                name="authentication_tokens_extracted",
                attachment_type=allure.attachment_type.TEXT,
            )

            return cls(tokens=tokens)

    def _get_timestamp(self) -> str:
        """Generate timestamp for unique naming."""
        return str(int(time.time()))

    def _generate_workspace_name(self) -> str:
        """Generate unique workspace name."""
        timestamp = self._get_timestamp()
        return f"qa-test-workspace-{timestamp}"

    def _generate_service_name(self, service_type: str) -> str:
        """Generate unique service name."""
        timestamp = self._get_timestamp()
        return f"qa-{service_type}-{timestamp}"

    @allure.step("Create Workspace via API")
    def create_workspace(self, workspace_name: str | None = None) -> dict[str, Any]:
        """
        Create a new workspace.

        Args:
            workspace_name: Optional custom workspace name

        Returns:
            Dictionary containing workspace details including UUID
        """
        if workspace_name is None:
            workspace_name = self._generate_workspace_name()

        payload = {
            "members": [self.user_email],
            "name": workspace_name,
            "description": f"Automated QA Test Workspace - {workspace_name}",
            "predefinedQueryTemplates": [],
            "type": self.workspace_type,
            "policy": {
                "approvalPolicy": {
                    "approvalPolicyType": "all_members",
                    "approvalGroups": [],
                },
                "runPolicy": {
                    "runPolicyType": "all_members",
                    "allowlistUserEmails": [],
                },
            },
        }

        # Log request details
        allure.attach(
            json.dumps(payload, indent=2),
            name="workspace_creation_request",
            attachment_type=allure.attachment_type.JSON,
        )

        try:
            # Use the existing API service to make authenticated request
            response = self.api_service.make_request(
                endpoint="/workspace",
                tokens=self.tokens,
                method="POST",
                json=payload,
            )

            response.raise_for_status()
            workspace_data = cast("dict[str,Any]", response.json())

            # Log response details
            allure.attach(
                json.dumps(workspace_data, indent=2),
                name="workspace_creation_response",
                attachment_type=allure.attachment_type.JSON,
            )

        except requests.RequestException as e:
            error_details = {
                "error": str(e),
                "endpoint": "/workspace",
                "payload": payload,
                "status_code": getattr(e.response, "status_code", "N/A"),
                "response_text": getattr(e.response, "text", "N/A"),
            }

            allure.attach(
                json.dumps(error_details, indent=2),
                name="workspace_creation_error",
                attachment_type=allure.attachment_type.JSON,
            )

            print(f"[ERROR] Failed to create workspace: {e}")
            raise

        else:
            print(f"[INFO] Workspace created successfully: {workspace_data.get('uuid')}")
            return workspace_data

    @allure.step("Create Service via API")
    def create_service(self, workspace_uuid: str, service_config: ServiceConfig) -> dict[str, Any]:
        """
        Create a service in the specified workspace.

        Args:
            workspace_uuid: UUID of the workspace
            service_config: Service configuration object

        Returns:
            Dictionary containing service details including UUID
        """
        payload = {
            "name": service_config.name,
            "serviceType": "redaction" if service_config.service_type.startswith("redaction_") else service_config.service_type,
            "configuration": service_config.configuration,
        }

        # Log request details
        allure.attach(
            json.dumps(payload, indent=2),
            name=f"{service_config.service_type}_creation_request",
            attachment_type=allure.attachment_type.JSON,
        )

        try:
            # Use the existing API service to make authenticated request
            response = self.api_service.make_request(
                endpoint=f"/workspace/{workspace_uuid}/service",
                tokens=self.tokens,
                method="POST",
                json=payload,
            )

            response.raise_for_status()
            service_data = cast("dict[str,Any]", response.json())

            # Log response details
            allure.attach(
                json.dumps(service_data, indent=2),
                name=f"{service_config.service_type}_creation_response",
                attachment_type=allure.attachment_type.JSON,
            )

        except requests.RequestException as e:
            error_details = {
                "error": str(e),
                "endpoint": f"/workspace/{workspace_uuid}/service",
                "payload": payload,
                "service_type": service_config.service_type,
                "status_code": getattr(e.response, "status_code", "N/A"),
                "response_text": getattr(e.response, "text", "N/A"),
            }

            allure.attach(
                json.dumps(error_details, indent=2),
                name=f"{service_config.service_type}_creation_error",
                attachment_type=allure.attachment_type.JSON,
            )

            print(f"[ERROR] Failed to create {service_config.service_type} service: {e}")
            raise

        else:
            print(f"[INFO] {service_config.service_type} service created: {service_data.get('uuid')}")
            return service_data

    def get_redaction_service_config(self, redaction_type: str = "basic") -> ServiceConfig:
        """
        Get configuration for redaction service based on type.

        Args:
            redaction_type: Type of redaction service
                - "basic": No sanitization
                - "email": EMAIL_ADDRESS sanitization
                - "multiple": URL, IBAN_CODE, PHONE_NUMBER sanitization
                - "romanian_plates": Custom Romanian license plate sanitization
                - "mixed": Combines custom regex patterns with predefined categories
                - "no_sanitization": Empty configuration

        Returns:
            ServiceConfig object for the specified redaction type
        """
        base_name = self._generate_service_name("redaction")
        name = f"{base_name}-{redaction_type}"

        configs: dict[str, dict[str, Any]] = {
            "basic": {
                "redactionConfig": {
                    "custom_regexes": [],
                    "predefined_categories": [],
                },
            },
            "email": {
                "redactionConfig": {
                    "custom_regexes": [],
                    "predefined_categories": ["EMAIL_ADDRESS"],
                },
            },
            "multiple": {
                "redactionConfig": {
                    "custom_regexes": [],
                    "predefined_categories": ["URL", "IBAN_CODE", "PHONE_NUMBER"],
                },
            },
            "romanian_plates": {
                "redactionConfig": {
                    "custom_regexes": [
                        {
                            "category": "ROMANIAN_LICENSE_PLATE",
                            "regex_pattern": "\\b[A-Z]{1,2}[-\\s]?\\d{2,3}[-\\s]?[A-Z]{2,3}\\b",
                        },
                    ],
                    "predefined_categories": [],
                },
            },
            "mixed": {
                "redactionConfig": {
                    "custom_regexes": [
                        {
                            "category": "ROMANIAN_LICENSE_PLATE",
                            "regex_pattern": "\\b[A-Z]{1,2}[-\\s]?\\d{2,3}[-\\s]?[A-Z]{2,3}\\b",
                        },
                    ],
                    "predefined_categories": ["EMAIL_ADDRESS", "PHONE_NUMBER", "URL"],
                },
            },
            "no_sanitization": {
                "redactionConfig": {
                    "custom_regexes": [],
                    "predefined_categories": [],
                },
            },
        }

        if redaction_type not in configs:
            msg = f"Unknown redaction type: {redaction_type}. Available types: {list(configs.keys())}"
            raise ValueError(msg)

        return ServiceConfig(
            name=name,
            service_type=f"redaction_{redaction_type}",
            configuration=configs[redaction_type],
        )

    @allure.step("Create Complete Workspace Setup")
    def create_workspace_with_services(self, redaction_types: list[str] | None = None) -> dict[str, Any]:
        """
        Create workspace with specified redaction services.

        Args:
            redaction_types: List of redaction service types to create

        Returns:
            Dictionary containing workspace UUID and all service UUIDs
        """
        if redaction_types is None:
            redaction_types = ["basic", "email", "multiple", "romanian_plates", "mixed", "no_sanitization"]

        # Create workspace
        workspace_data = self.create_workspace()
        workspace_uuid = workspace_data["uuid"]

        setup_data = {
            "workspace_uuid": workspace_uuid,
            "workspace_data": workspace_data,
            "services": {},
        }

        try:
            # Create redaction services
            for redaction_type in redaction_types:
                redaction_config = self.get_redaction_service_config(redaction_type)
                redaction_service = self.create_service(workspace_uuid, redaction_config)
                setup_data["services"][f"redaction_{redaction_type}"] = {
                    "uuid": redaction_service["uuid"],
                    "data": redaction_service,
                }

            # Log complete setup
            summary = {
                "workspace_uuid": workspace_uuid,
                "redaction_services": {
                    key: value["uuid"] for key, value in setup_data["services"].items() if key.startswith("redaction_")
                },
            }

            allure.attach(
                json.dumps(summary, indent=2),
                name="complete_workspace_setup_summary",
                attachment_type=allure.attachment_type.JSON,
            )

        except Exception as e:
            print(f"[ERROR] Failed to create complete workspace setup: {e}")
            # Try to cleanup if workspace was created but services failed
            with contextlib.suppress(builtins.BaseException):
                self.archive_workspace(workspace_uuid)
            raise

        else:
            print(f"[INFO] Complete workspace setup created: {workspace_uuid}")
            return setup_data

    @allure.step("Archive Workspace")
    def archive_workspace(self, workspace_uuid: str) -> bool:
        """
        Archive a workspace (deletion is not allowed, so we archive instead).

        Args:
            workspace_uuid: UUID of the workspace to archive

        Returns:
            True if archiving was successful, False otherwise
        """
        payload = {"archived": True}

        try:
            # Use the existing API service to make authenticated request
            response = self.api_service.make_request(
                endpoint=f"/workspace/{workspace_uuid}",
                tokens=self.tokens,
                method="PATCH",
                json=payload,
            )

            response.raise_for_status()

            allure.attach(
                f"Workspace {workspace_uuid} archived successfully",
                name="workspace_archival_success",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Log the request details
            allure.attach(
                json.dumps(payload, indent=2),
                name="workspace_archival_request",
                attachment_type=allure.attachment_type.JSON,
            )

        except requests.RequestException as e:
            error_details = {
                "error": str(e),
                "workspace_uuid": workspace_uuid,
                "endpoint": f"/workspace/{workspace_uuid}",
                "method": "PATCH",
                "payload": payload,
                "status_code": getattr(e.response, "status_code", "N/A"),
                "response_text": getattr(e.response, "text", "N/A"),
            }

            allure.attach(
                json.dumps(error_details, indent=2),
                name="workspace_archival_error",
                attachment_type=allure.attachment_type.JSON,
            )

            print(f"[ERROR] Failed to archive workspace {workspace_uuid}: {e}")
            return False

        else:
            print(f"[INFO] Workspace archived successfully: {workspace_uuid}")
            return True

    def cleanup_session(self) -> None:
        """Clean up the session."""
        # No specific cleanup needed since we're using the existing API service
