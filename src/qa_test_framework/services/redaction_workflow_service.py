"""
Redaction Workflow Service for managing Agentic Workflows with Redaction/Unredaction nodes.
"""

import base64
import json
import logging
import os
import time
import typing
import uuid
from dataclasses import dataclass
from typing import Any, cast

import allure
import requests
from opaque.workflow import WorkflowService

from qa_test_framework.utils.config import Config

# Set up logger
logger = logging.getLogger(__name__)


@dataclass
class WorkflowNode:
    """Configuration for a workflow node."""

    node_def_id: str
    instance_id: str
    name: str
    configuration: dict[str, Any]


@dataclass
class WorkflowEdge:
    """Configuration for a workflow edge."""

    from_node: str
    from_link: str
    to_node: str
    to_link: str


@dataclass
class UINode:
    """UI positioning for a workflow node."""

    instance_id: str
    x_pos: float
    y_pos: float


class RedactionWorkflowService:
    """Service for managing redaction workflows through Agentic Workflow APIs."""

    # Default node positions for UI
    START_NODE_POS = (0, 0)
    END_NODE_POS = (1240, 0)
    REDACT_NODE_POS = (587.34, -110.14)
    UNREDACT_NODE_POS = (900, -110.14)

    # Default regex configurations - must be a list of pattern objects
    DEFAULT_ZIP_REGEX: typing.Final[list[dict[str, str]]] = [
        {
            "regex_pattern": "\\b\\d{5}(?:-\\d{4})?\\b",
            "category": "Zip Code",
        },
    ]

    def __init__(self, tokens: dict[str, str]) -> None:
        """Initialize the Redaction Workflow Service.

        Args:
            tokens: Authentication tokens from UI login
        """
        self.tokens = tokens
        self.base_url = Config.get_opaque_rest_url()
        self.dataplane_domain = os.getenv("OPAQUE_DATAPLANE_DOMAIN")

        # Set SDK environment variables with correct names
        if self.dataplane_domain:
            os.environ["OPAQUE_DATAPLANE_URL"] = self.dataplane_domain  # SDK expects just the domain, not full URL
        os.environ["OPAQUE_REST_URL"] = self.base_url

        # Create a proper base64-encoded API key for the SDK
        # The SDK expects a base64-encoded JSON object with the tokens
        api_key_data = {
            "refresh_token": self.tokens.get("refreshTokenCookie", ""),
            "session_token": self.tokens.get("sessionTokenCookie", ""),
            "user_identity_secret": self.tokens.get("userIdentitySecret", ""),
        }
        api_key_json = json.dumps(api_key_data)
        api_key_base64 = base64.b64encode(api_key_json.encode("utf-8")).decode("utf-8")
        os.environ["OPAQUE_API_KEY"] = api_key_base64

        print(f"[DEBUG] Set OPAQUE_DATAPLANE_URL: {self.dataplane_domain}")  # Just domain, no https://
        print(f"[DEBUG] Set OPAQUE_REST_URL: {self.base_url}")
        print(f"[DEBUG] Set OPAQUE_API_KEY: base64-encoded token data ({len(api_key_base64)} chars)")
        print(f"[DEBUG] Expected workflow URL format: https://{{workflow_uuid}}.{self.dataplane_domain}")

    def _extract_api_key_from_tokens(self) -> str | None:
        """Extract API key from authentication tokens."""
        # This would need to be implemented based on how tokens are structured
        # For now, return None and rely on environment variable
        return None

    def make_request(self, method: str, endpoint: str, **kwargs: Any) -> requests.Response:
        """Make authenticated API request."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        headers = kwargs.pop("headers", {})
        headers.update(
            {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.tokens.get('sessionTokenCookie', '')}",
                "Cookie": f"sessionTokenCookie={self.tokens.get('sessionTokenCookie', '')}; refreshTokenCookie={self.tokens.get('refreshTokenCookie', '')}; userIdentitySecret={self.tokens.get('userIdentitySecret', '')}",
            },
        )
        kwargs["headers"] = headers

        timeout = kwargs.pop("timeout", 60 * 2)

        response = requests.request(method, url, timeout=timeout, **kwargs)

        # Log request/response for debugging
        allure.attach(
            f"Request: {method} {url}\nHeaders: {dict(headers)}\nBody: {kwargs.get('json', 'N/A')}",
            name=f"api_request_{endpoint.replace('/', '_')}",
            attachment_type=allure.attachment_type.TEXT,
        )

        allure.attach(
            f"Response: {response.status_code}\n{response.text}",
            name=f"api_response_{endpoint.replace('/', '_')}",
            attachment_type=allure.attachment_type.TEXT,
        )

        return response

    @allure.step("Create workspace for redaction testing")
    def create_workspace(self, workspace_name: str | None = None) -> dict[str, Any]:
        """Create a new workspace for testing."""
        if not workspace_name:
            timestamp = str(int(time.time()))
            workspace_name = f"qa-redaction-workspace-{timestamp}"

        # Get current user from config - use the actual username from .env.dev
        config = Config()
        current_user = config.USERNAME

        # Use the correct workspace payload structure matching your example
        payload = {
            "members": [current_user],
            "name": workspace_name,
            "description": f"QA Redaction Testing Workspace - {workspace_name}",
            "predefinedQueryTemplates": [],
            "type": "agentic",  # Changed from "analytics" to "agentic"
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

        response = self.make_request("POST", "workspace", json=payload)
        response.raise_for_status()
        return cast("dict[str, Any]", response.json())

    @allure.step("Create redaction workflow")
    def create_workflow(
        self,
        workspace_uuid: str,
        workflow_name: str | None = None,
        workflow_type: str = "simple",
        regex_patterns: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """Create a redaction workflow in the specified workspace.

        Args:
            workspace_uuid: UUID of the workspace
            workflow_name: Name for the workflow
            workflow_type: Type of workflow ("simple" or "roundtrip")
            regex_patterns: Optional list of regex patterns for multi-pattern workflows

        Returns:
            Created workflow data
        """
        if not workflow_name:
            timestamp = str(int(time.time()))
            workflow_name = f"qa-redaction-workflow-{timestamp}"

        # Create basic workflow
        payload = {
            "name": workflow_name,
            "description": f"QA Redaction Workflow - {workflow_name}",
            "workflowGraph": {"nodes": [], "edges": []},
            "uiDefinition": {},
        }

        endpoint = f"workspace/{workspace_uuid}/workflow"
        response = self.make_request("POST", endpoint, json=payload)
        response.raise_for_status()

        workflow_data = cast("dict[str, Any]", response.json())
        workflow_uuid = workflow_data["uuid"]

        # Configure the workflow based on type
        if workflow_type == "simple":
            self._configure_simple_redaction_workflow(workflow_uuid)
        elif workflow_type == "roundtrip":
            self._configure_redact_unredact_workflow(workflow_uuid)
        elif workflow_type == "multi_pattern":
            if not regex_patterns:
                msg = "regex_patterns must be provided for multi_pattern workflow type"
                raise ValueError(msg)
            self._configure_multi_pattern_redaction_workflow(workflow_uuid, regex_patterns)
        else:
            msg = f"Unknown workflow type: {workflow_type}"
            raise ValueError(msg)

        return workflow_data

    def _configure_simple_redaction_workflow(self, workflow_uuid: str) -> None:
        """Configure a simple redaction workflow (Start → Redact → End)."""
        redact_instance_id = str(uuid.uuid4())

        # Create workflow graph with redact node
        workflow_graph = {
            "nodes": [
                {
                    "node_def_id": "opaque.agent.redact_service.v1",
                    "instance_id": redact_instance_id,
                    "name": "OPAQUE Redact Service",
                    "configuration": {
                        "base_url": "",
                        "regexes": json.dumps(self.DEFAULT_ZIP_REGEX),
                    },
                },
            ],
            "edges": [
                {
                    "from": {"node": "opaque.node.start.v1", "link": "results"},
                    "to": {"node": redact_instance_id, "link": "redact"},
                },
                {
                    "from": {"node": redact_instance_id, "link": "redacted"},
                    "to": {"node": "opaque.node.end.v1", "link": "results"},
                },
            ],
        }

        ui_definition = {
            "nodes": [
                {
                    "instance_id": "opaque.node.start.v1",
                    "X_pos": self.START_NODE_POS[0],
                    "Y_pos": self.START_NODE_POS[1],
                },
                {"instance_id": "opaque.node.end.v1", "X_pos": self.END_NODE_POS[0], "Y_pos": self.END_NODE_POS[1]},
                {"instance_id": redact_instance_id, "X_pos": self.REDACT_NODE_POS[0], "Y_pos": self.REDACT_NODE_POS[1]},
            ],
        }

        self._update_workflow(workflow_uuid, workflow_graph, ui_definition)

    def _configure_redact_unredact_workflow(self, workflow_uuid: str) -> None:
        """Configure a redact → unredact workflow (Start → Redact → Unredact → End)."""
        redact_instance_id = str(uuid.uuid4())
        unredact_instance_id = str(uuid.uuid4())

        workflow_graph = {
            "nodes": [
                {
                    "node_def_id": "opaque.agent.redact_service.v1",
                    "instance_id": redact_instance_id,
                    "name": "OPAQUE Redact Service",
                    "configuration": {
                        "base_url": "",
                        "regexes": json.dumps(self.DEFAULT_ZIP_REGEX),
                    },
                },
                {
                    "node_def_id": "opaque.agent.unredact_service.v1",
                    "instance_id": unredact_instance_id,
                    "name": "OPAQUE Unredact Service",
                    "configuration": {
                        "base_url": "",
                    },
                },
            ],
            "edges": [
                {
                    "from": {"node": "opaque.node.start.v1", "link": "results"},
                    "to": {"node": redact_instance_id, "link": "redact"},
                },
                {
                    "from": {"node": redact_instance_id, "link": "redacted"},
                    "to": {"node": unredact_instance_id, "link": "text"},
                },
                {
                    "from": {"node": redact_instance_id, "link": "redactions"},
                    "to": {"node": unredact_instance_id, "link": "redactions"},
                },
                {
                    "from": {"node": unredact_instance_id, "link": "text"},
                    "to": {"node": "opaque.node.end.v1", "link": "results"},
                },
            ],
        }

        ui_definition = {
            "nodes": [
                {
                    "instance_id": "opaque.node.start.v1",
                    "X_pos": self.START_NODE_POS[0],
                    "Y_pos": self.START_NODE_POS[1],
                },
                {"instance_id": "opaque.node.end.v1", "X_pos": self.END_NODE_POS[0], "Y_pos": self.END_NODE_POS[1]},
                {"instance_id": redact_instance_id, "X_pos": self.REDACT_NODE_POS[0], "Y_pos": self.REDACT_NODE_POS[1]},
                {
                    "instance_id": unredact_instance_id,
                    "X_pos": self.UNREDACT_NODE_POS[0],
                    "Y_pos": self.UNREDACT_NODE_POS[1],
                },
            ],
        }

        self._update_workflow(workflow_uuid, workflow_graph, ui_definition)

    def _configure_multi_pattern_redaction_workflow(self, workflow_uuid: str, regex_patterns: list[dict[str, str]]) -> None:
        """Configure a redaction workflow with multiple regex patterns."""
        redact_instance_id = str(uuid.uuid4())

        # Create workflow graph with redact node using multiple patterns
        workflow_graph = {
            "nodes": [
                {
                    "node_def_id": "opaque.agent.redact_service.v1",
                    "instance_id": redact_instance_id,
                    "name": "OPAQUE Multi-Pattern Redact Service",
                    "configuration": {
                        "base_url": "",
                        "regexes": json.dumps(regex_patterns),
                    },
                },
            ],
            "edges": [
                {
                    "from": {"node": "opaque.node.start.v1", "link": "results"},
                    "to": {"node": redact_instance_id, "link": "redact"},
                },
                {
                    "from": {"node": redact_instance_id, "link": "redacted"},
                    "to": {"node": "opaque.node.end.v1", "link": "results"},
                },
            ],
        }

        ui_definition = {
            "nodes": [
                {
                    "instance_id": "opaque.node.start.v1",
                    "X_pos": self.START_NODE_POS[0],
                    "Y_pos": self.START_NODE_POS[1],
                },
                {"instance_id": "opaque.node.end.v1", "X_pos": self.END_NODE_POS[0], "Y_pos": self.END_NODE_POS[1]},
                {"instance_id": redact_instance_id, "X_pos": self.REDACT_NODE_POS[0], "Y_pos": self.REDACT_NODE_POS[1]},
            ],
        }

        self._update_workflow(workflow_uuid, workflow_graph, ui_definition)

    @allure.step("Update workflow configuration")
    def _update_workflow(self, workflow_uuid: str, workflow_graph: dict[str, Any], ui_definition: dict[str, Any]) -> None:
        """Update workflow with configuration."""
        payload = {
            "workflowGraph": workflow_graph,
            "uiDefinition": ui_definition,
        }

        response = self.make_request("PATCH", f"workflow/{workflow_uuid}", json=payload)
        response.raise_for_status()

    @allure.step("Update workflow regex patterns")
    def update_workflow_regex(self, workflow_uuid: str, regex_patterns: list[dict[str, str]]) -> None:
        """Update the regex configuration in an existing workflow.

        Args:
            workflow_uuid: UUID of the workflow to update
            regex_patterns: List of regex pattern objects with 'regex_pattern' and 'category' keys
        """
        # First, get current workflow configuration
        response = self.make_request("GET", f"workflow/{workflow_uuid}")
        response.raise_for_status()
        current_config = response.json()

        # Update regex in the redact node - must be a list of pattern objects
        workflow_graph = current_config["workflowGraph"]
        for node in workflow_graph["nodes"]:
            if node["node_def_id"] == "opaque.agent.redact_service.v1":
                node["configuration"]["regexes"] = json.dumps(regex_patterns)  # Now expects a list

        # Update the workflow
        payload = {
            "workflowGraph": workflow_graph,
            "uiDefinition": current_config["uiDefinition"],
        }

        response = self.make_request("PATCH", f"workflow/{workflow_uuid}", json=payload)
        response.raise_for_status()

    @allure.step("Request workflow review")
    def request_workflow_review(self, workflow_uuid: str) -> dict[str, Any]:
        """Request review for the workflow."""
        # Get current workflow configuration
        response = self.make_request("GET", f"workflow/{workflow_uuid}")
        response.raise_for_status()
        current_config = response.json()

        payload = {
            "workflowGraph": current_config["workflowGraph"],
        }

        response = self.make_request("POST", f"workflow/{workflow_uuid}/request-review", json=payload)
        response.raise_for_status()
        return cast("dict[str, Any]", response.json())

    @allure.step("Launch workflow")
    def launch_workflow(self, workflow_uuid: str) -> dict[str, Any]:
        """Launch the workflow."""
        response = self.make_request("POST", f"workflow/{workflow_uuid}/launch-workflow", json={})
        response.raise_for_status()
        return cast("dict[str, Any]", response.json())

    @allure.step("Wait for workflow to become live")
    def wait_for_workflow_live(self, workflow_uuid: str, timeout_seconds: int = 120, poll_interval: int = 1) -> dict[str, Any]:
        """Wait for workflow to reach 'live' status.

        Args:
            workflow_uuid: UUID of the workflow to monitor
            timeout_seconds: Maximum time to wait (default: 5 minutes)
            poll_interval: Time between status checks in seconds (default: 1 second)

        Returns:
            Final workflow data when live

        Raises:
            TimeoutError: If workflow doesn't become live within timeout
            Exception: If workflow enters error state
        """
        start_time = time.time()

        while True:
            elapsed_time = time.time() - start_time

            if elapsed_time > timeout_seconds:
                msg = f"Workflow {workflow_uuid} did not become live within {timeout_seconds} seconds"
                raise TimeoutError(msg)

            # Get current workflow status
            response = self.make_request("GET", f"workflow/{workflow_uuid}")
            response.raise_for_status()
            workflow_data = cast("dict[str, Any]", response.json())

            current_status = workflow_data.get("status", "unknown")
            logger.info("[DEBUG] Workflow %s status: %s (elapsed: %s seconds)", workflow_uuid, current_status, elapsed_time)

            if current_status == "live":
                logger.info("[DEBUG] Workflow %s is now live after %s seconds", workflow_uuid, elapsed_time)
                return workflow_data
            if current_status in ["failed", "error", "cancelled"]:
                error_message = workflow_data.get("errorMessage", "Unknown error")
                msg = f"Workflow {workflow_uuid} entered error state '{current_status}': {error_message}"
                raise Exception(msg)
            if current_status in ["launching", "accepted", "draft"]:
                # These are expected transitional states, continue waiting
                logger.info("[DEBUG] Workflow %s in transitional state: %s", workflow_uuid, current_status)
            else:
                # Log unexpected status but continue waiting
                logger.warning("[DEBUG] Workflow %s in unexpected status: %s", workflow_uuid, current_status)

            # Wait before next poll
            time.sleep(poll_interval)

    def _execute_redaction_internal(
        self,
        workflow_uuid: str,
        text_input: str,
    ) -> dict[str, Any]:
        """Internal implementation for executing redaction without Allure parameter capture."""

        # Log environment variables and URL construction details
        dataplane_url = os.getenv("OPAQUE_DATAPLANE_URL", "NOT_SET")
        rest_url = os.getenv("OPAQUE_REST_URL", "NOT_SET")
        api_key_len = len(os.getenv("OPAQUE_API_KEY", "")) if os.getenv("OPAQUE_API_KEY") else 0

        logger.info("[DEBUG] Workflow UUID: %s", workflow_uuid)
        logger.info("[DEBUG] OPAQUE_DATAPLANE_URL: %s", dataplane_url)
        logger.info("[DEBUG] OPAQUE_REST_URL: %s", rest_url)
        logger.info("[DEBUG] API Key length: %s", api_key_len)

        # Construct the expected workflow URL (same logic as in workflow.py)
        expected_workflow_url = f"https://{workflow_uuid}.{dataplane_url}"
        logger.info("[DEBUG] Expected workflow URL: %s", expected_workflow_url)

        # Create workflow service instance
        workflow_service = WorkflowService(workflow_uuid=uuid.UUID(workflow_uuid))

        # Define input payload - workflow expects an array, not a string
        redact_request = {"redact": [text_input]}  # Note the square brackets

        # Log payload with size limitation for console output
        payload_for_logging = {"redact": [text_input]}
        if len(text_input) > 10000:  # Limit to 10k characters for logging
            truncated_text = text_input[:10000] + f"... [TRUNCATED - Total length: {len(text_input):,} chars]"
            payload_for_logging = {"redact": [truncated_text]}

        logger.info("[DEBUG] Submitting request to workflow with payload: %s", payload_for_logging)

        # Submit request and get response (no retry logic - handled in launch_and_wait_for_workflow)
        response = workflow_service.submit(inputs=redact_request)
        logger.info("[DEBUG] Received response: %s", response)

        # Truncate response for Allure to avoid 20MB limit issues
        response_for_allure: dict[str, list[str] | str] = {}
        for key, value in response.items():
            if key == "text" and isinstance(value, list):
                # Handle text array - truncate each text item
                truncated_texts = []
                for text_item in value:
                    if isinstance(text_item, str) and len(text_item) > 1000:
                        truncated_texts.append(text_item[:1000] + f"... [TRUNCATED - Total length: {len(text_item):,} chars]")
                    else:
                        truncated_texts.append(text_item)
                response_for_allure[key] = truncated_texts
            elif isinstance(value, str) and len(value) > 1000:
                # Truncate any other long string fields
                response_for_allure[key] = value[:1000] + "... [TRUNCATED]"
            else:
                # Copy other fields as-is
                response_for_allure[key] = value

        allure.attach(
            json.dumps(response_for_allure, indent=2),
            name="redaction_workflow_response",
            attachment_type=allure.attachment_type.JSON,
        )
        return response

    @allure.step("Execute redaction workflow")
    def execute_redaction(
        self,
        workflow_uuid: str,
        text_input: str,
    ) -> dict[str, Any]:
        """Execute the redaction workflow with given text input. This wrapper is Allure-decorated and will capture parameters.
        Prefer execute_redaction_safe for very large inputs to avoid Allure parameter bloat."""
        return self._execute_redaction_internal(workflow_uuid, text_input)

    def execute_redaction_safe(
        self,
        workflow_uuid: str,
        text_input: str,
    ) -> dict[str, Any]:
        """Execute the redaction workflow without Allure function parameter capture.
        Uses an Allure step context with a static title and trims any large attachments internally."""
        with allure.step("Execute redaction workflow (safe)"):
            return self._execute_redaction_internal(workflow_uuid, text_input)

    @allure.step("Stop workflow")
    def stop_workflow(self, workflow_uuid: str) -> None:
        """Stop the running workflow."""
        response = self.make_request("POST", f"workflow/{workflow_uuid}/stop-workflow", json={})
        response.raise_for_status()

    @allure.step("Cancel workflow review")
    def cancel_workflow_review(self, workflow_uuid: str) -> None:
        """Cancel workflow review."""
        response = self.make_request("POST", f"workflow/{workflow_uuid}/cancel-review", json={})
        response.raise_for_status()

    @allure.step("Delete workflow")
    def delete_workflow(self, workflow_uuid: str) -> None:
        """Delete the workflow."""
        response = self.make_request("DELETE", f"workflow/{workflow_uuid}", json={})
        response.raise_for_status()

    @allure.step("Archive workspace")
    def archive_workspace(self, workspace_uuid: str) -> None:
        """Archive the workspace."""
        payload = {"archived": True}
        response = self.make_request("PATCH", f"workspace/{workspace_uuid}", json=payload)
        response.raise_for_status()

    @allure.step("Delete workspace")
    def delete_workspace(self, workspace_uuid: str) -> None:
        """Delete the workspace."""
        response = self.make_request("DELETE", f"workspace/{workspace_uuid}", json={})
        response.raise_for_status()
