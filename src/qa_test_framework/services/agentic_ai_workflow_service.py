"""
Agentic AI workflow service for managing generic LLM workflows.
"""

import base64
import json
import os
import time
import uuid
from collections.abc import Iterable
from dataclasses import asdict
from typing import Any, cast

import allure
from opaque.attestation.appraiser import Appraisal
from opaque.workflow import (
    WorkflowService,
    WorkflowSubmitOptions,
)

from qa_test_framework.services.opaque_api_service import OpaqueAPIService
from qa_test_framework.utils.config import Config


class AgenticAIWorkflowService:
    """Service layer wrapping core workflow lifecycle operations for agentic AI workflows."""

    def __init__(self, tokens: dict[str, str]) -> None:
        self.tokens = tokens
        self.api_service = OpaqueAPIService()
        self.version = Config.VERSION
        self._prepare_sdk_environment()

    def _prepare_sdk_environment(self) -> None:
        """Configure environment variables required by the Opaque SDK."""
        dataplane_domain = os.getenv("OPAQUE_DATAPLANE_DOMAIN")
        if dataplane_domain:
            os.environ["OPAQUE_DATAPLANE_URL"] = dataplane_domain

        os.environ["OPAQUE_REST_URL"] = Config.get_opaque_rest_url()

        api_key_payload = {
            "refresh_token": self.tokens.get("refreshTokenCookie", ""),
            "session_token": self.tokens.get("sessionTokenCookie", ""),
            "user_identity_secret": self.tokens.get("userIdentitySecret", ""),
        }
        encoded_key = base64.b64encode(json.dumps(api_key_payload).encode("utf-8")).decode("utf-8")
        os.environ["OPAQUE_API_KEY"] = encoded_key

    def _endpoint(self, relative: str) -> str:
        """Format endpoint with API version."""
        return f"{relative.lstrip('/')}"

    def make_request(self, method: str, endpoint: str, **kwargs: Any) -> Any:
        """Execute authenticated request and raise for status."""
        response = self.api_service.make_request(
            endpoint=self._endpoint(endpoint),
            tokens=self.tokens,
            method=method,
            **kwargs,
        )
        try:
            response.raise_for_status()
        except Exception:
            # Attach error details for debugging
            try:
                error_body = response.json()
                error_msg = json.dumps({"error_response": error_body, "status_code": response.status_code}, indent=2)
                allure.attach(
                    error_msg,
                    name="api_error_response",
                    attachment_type=allure.attachment_type.JSON,
                )
            except Exception:
                error_msg = f"Status: {response.status_code}\nResponse: {response.text}"
                allure.attach(
                    error_msg,
                    name="api_error_response",
                    attachment_type=allure.attachment_type.TEXT,
                )
            raise
        return response

    @allure.step("Create agentic workspace")
    def create_workspace(self, workspace_name: str | None = None) -> dict[str, Any]:
        """Create a new agentic workspace for testing."""
        if workspace_name is None:
            workspace_name = f"qa-agentic-workspace-{int(time.time())}"

        config = Config()
        payload = {
            "members": [config.USERNAME],
            "name": workspace_name,
            "description": f"QA Agentic Testing Workspace - {workspace_name}",
            "predefinedQueryTemplates": [],
            "type": "agentic",
            "policy": {
                "approvalPolicy": {"approvalPolicyType": "all_members", "approvalGroups": []},
                "runPolicy": {"runPolicyType": "all_members", "allowlistUserEmails": []},
            },
        }

        response = self.make_request("POST", "workspace", json=payload)
        workspace_data = cast("dict[str, Any]", response.json())
        allure.attach(
            json.dumps({"request": payload, "response": workspace_data}, indent=2),
            name="workspace_creation_details",
            attachment_type=allure.attachment_type.JSON,
        )
        return workspace_data

    @allure.step("Create empty workflow")
    def create_workflow(self, workspace_uuid: str, workflow_name: str | None = None) -> dict[str, Any]:
        """Create an empty workflow shell within the specified workspace."""
        if workflow_name is None:
            workflow_name = f"qa-agentic-workflow-{int(time.time())}"

        payload = {
            "name": workflow_name,
            "description": f"QA Agentic Workflow - {workflow_name}",
            "workflowGraph": {"nodes": [], "edges": []},
            "uiDefinition": {},
        }

        endpoint = f"workspace/{workspace_uuid}/workflow"
        response = self.make_request("POST", endpoint, json=payload)
        workflow_data = cast("dict[str, Any]", response.json())
        allure.attach(
            json.dumps({"request": payload, "response": workflow_data}, indent=2),
            name="workflow_creation_details",
            attachment_type=allure.attachment_type.JSON,
        )
        return workflow_data

    @allure.step("Patch workflow configuration")
    def patch_workflow(self, workflow_uuid: str, workflow_payload: dict[str, Any]) -> dict[str, Any]:
        """Patch workflow definition with provided graph and UI configuration."""
        endpoint = f"workflow/{workflow_uuid}"
        response = self.make_request("PATCH", endpoint, json=workflow_payload)
        response_data = cast("dict[str, Any]", response.json())
        sanitized_payload = self._sanitize_payload(workflow_payload)
        allure.attach(
            json.dumps({"request": sanitized_payload, "response": response_data}, indent=2),
            name="workflow_patch_details",
            attachment_type=allure.attachment_type.JSON,
        )
        return response_data

    @allure.step("Request workflow review")
    def request_review(self, workflow_uuid: str, workflow_graph: dict[str, Any] | None = None) -> dict[str, Any]:
        """Request review for the workflow."""
        payload: dict[str, Any] = {}
        if workflow_graph is None:
            workflow_state = self.get_workflow(workflow_uuid)
            workflow_graph = workflow_state.get("workflowGraph")
        if workflow_graph:
            payload["workflowGraph"] = workflow_graph

        endpoint = f"workflow/{workflow_uuid}/request-review"
        response = self.make_request("POST", endpoint, json=payload)
        response_data = cast("dict[str, Any]", response.json())
        allure.attach(
            json.dumps(
                {"request": self._sanitize_payload(payload), "response": response_data},
                indent=2,
            ),
            name="workflow_review_response",
            attachment_type=allure.attachment_type.JSON,
        )
        return response_data

    @allure.step("Launch workflow")
    def launch_workflow(self, workflow_uuid: str) -> dict[str, Any]:
        """Launch the workflow."""
        endpoint = f"workflow/{workflow_uuid}/launch-workflow"
        response = self.make_request("POST", endpoint, json={})
        response_data = cast("dict[str, Any]", response.json())
        allure.attach(
            json.dumps(response_data, indent=2),
            name="workflow_launch_response",
            attachment_type=allure.attachment_type.JSON,
        )
        return response_data

    @allure.step("Stop workflow")
    def stop_workflow(self, workflow_uuid: str) -> dict[str, Any]:
        """Stop a running workflow so it can return to draft."""
        endpoint = f"workflow/{workflow_uuid}/stop-workflow"
        response = self.make_request("POST", endpoint, json={})
        try:
            response_data = cast("dict[str, Any]", response.json())
        except ValueError:
            response_data = {"raw": response.text}
        allure.attach(
            json.dumps(response_data, indent=2),
            name="workflow_stop_response",
            attachment_type=allure.attachment_type.JSON,
        )
        return response_data

    @allure.step("Cancel workflow review")
    def cancel_review(self, workflow_uuid: str) -> dict[str, Any]:
        """Cancel an outstanding workflow review request."""
        endpoint = f"workflow/{workflow_uuid}/cancel-review"
        response = self.make_request("POST", endpoint, json={})
        try:
            response_data = cast("dict[str, Any]", response.json())
        except ValueError:
            response_data = {"raw": response.text}
        allure.attach(
            json.dumps(response_data, indent=2),
            name="workflow_cancel_review_response",
            attachment_type=allure.attachment_type.JSON,
        )
        return response_data

    @allure.step("Get workflow state")
    def get_workflow(self, workflow_uuid: str) -> dict[str, Any]:
        """Retrieve current workflow state."""
        response = self.make_request("GET", f"workflow/{workflow_uuid}")
        return cast("dict[str, Any]", response.json())

    @allure.step("Wait for workflow status")
    def wait_for_status(
        self,
        workflow_uuid: str,
        expected_statuses: Iterable[str],
        timeout_seconds: int = 120,
        poll_interval: float = 5.0,
    ) -> dict[str, Any]:
        """Poll workflow status until it matches one of the expected values."""
        end_time = time.time() + timeout_seconds
        expected = {status.lower() for status in expected_statuses}

        last_response = {}
        while time.time() < end_time:
            last_response = self.get_workflow(workflow_uuid)
            current_status = last_response.get("status", "").lower()
            if current_status in expected:
                return last_response
            time.sleep(poll_interval)

        msg = f"Workflow {workflow_uuid} did not reach expected status within {timeout_seconds}s. Last response: {last_response}"
        raise TimeoutError(
            msg,
        )

    @allure.step("Archive workspace")
    def archive_workspace(self, workspace_uuid: str) -> None:
        """Archive the workspace."""
        payload = {"archived": True}
        self.make_request("PATCH", f"workspace/{workspace_uuid}", json=payload)

    @allure.step("Delete workflow")
    def delete_workflow(self, workflow_uuid: str) -> None:
        """Delete workflow by UUID."""
        self.make_request("DELETE", f"workflow/{workflow_uuid}", json={})

    def build_openai_patch_payload(
        self,
        api_key: str,
        model_name: str = "gpt-4",
        temperature: float = 0.8,
        max_tokens: int = 4000,
        context_prompt: str = "You are a friendly AI that will answer all my questions.",
        *,
        guardrails_enabled: bool = False,
    ) -> dict[str, Any]:
        """Construct payload for OpenAI agentic workflow.

        Args:
            api_key: OpenAI API key
            model_name: Model name (default: "gpt-4")
            temperature: Temperature setting (default: 0.8)
            max_tokens: Maximum tokens (default: 4000)
            context_prompt: Context prompt for the AI (default: friendly AI prompt)
            guardrails_enabled: Whether to enable guardrails (default: False)

        Returns:
            Dictionary containing workflowGraph and uiDefinition
        """
        service_instance_id = str(uuid.uuid4())
        node_configuration: dict[str, Any] = {
            "guardrails_enabled": guardrails_enabled,
            "model_name": model_name,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "api_key": api_key,
            "context_prompt": context_prompt,
        }

        workflow_graph = {
            "nodes": [
                {
                    "node_def_id": "opaque.agent.openai_service.v1",
                    "instance_id": service_instance_id,
                    "name": "OpenAI Service",
                    "configuration": node_configuration,
                },
            ],
            "edges": [
                {
                    "from": {"node": "opaque.node.start.v1", "link": "results"},
                    "to": {"node": service_instance_id, "link": "prompt"},
                },
                {
                    "from": {"node": service_instance_id, "link": "response"},
                    "to": {"node": "opaque.node.end.v1", "link": "results"},
                },
            ],
        }

        ui_definition = {
            "nodes": [
                {"instance_id": "opaque.node.start.v1", "X_pos": 0, "Y_pos": 0},
                {"instance_id": "opaque.node.end.v1", "X_pos": 1240, "Y_pos": 0},
                {"instance_id": service_instance_id, "X_pos": 566.0, "Y_pos": -232.0},
            ],
        }

        return {"workflowGraph": workflow_graph, "uiDefinition": ui_definition}

    def build_vllm_patch_payload(
        self,
        model_name: str,
        api_url: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        context_prompt: str = "You are a friendly AI responding me nicely.",
        *,
        guardrails_enabled: bool = False,
    ) -> dict[str, Any]:
        """Construct payload for VLLM-based agentic workflows."""
        service_instance_id = str(uuid.uuid4())
        workflow_graph = {
            "nodes": [
                {
                    "node_def_id": "opaque.agent.vllm_service.v1",
                    "instance_id": service_instance_id,
                    "name": model_name,
                    "configuration": {
                        "guardrails_enabled": guardrails_enabled,
                        "model_name": model_name,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                        "api_url": api_url,
                        "context_prompt": context_prompt,
                    },
                },
            ],
            "edges": [
                {
                    "from": {"node": "opaque.node.start.v1", "link": "results"},
                    "to": {"node": service_instance_id, "link": "prompt"},
                },
                {
                    "from": {"node": service_instance_id, "link": "response"},
                    "to": {"node": "opaque.node.end.v1", "link": "results"},
                },
            ],
        }

        ui_definition = {
            "nodes": [
                {"instance_id": "opaque.node.start.v1", "X_pos": 0, "Y_pos": 0},
                {"instance_id": "opaque.node.end.v1", "X_pos": 1240, "Y_pos": 0},
                {"instance_id": service_instance_id, "X_pos": 566.0, "Y_pos": -232.0},
            ],
        }

        return {"workflowGraph": workflow_graph, "uiDefinition": ui_definition}

    def invoke_workflow(
        self,
        workflow_uuid: str,
        prompt: str,
        max_wait_seconds: int = 60,
        retry_interval_seconds: float = 2.0,
        *,
        request_report: bool = False,
        report_path: str | None = None,
        appraisal_path: str | None = None,
    ) -> dict[str, Any]:
        """Invoke workflow via Opaque Python SDK with transient retry handling.

        Args:
            workflow_uuid: Target workflow identifier.
            prompt: Prompt sent to the workflow.
            max_wait_seconds: Maximum time to keep retrying for transient errors.
            retry_interval_seconds: Delay between retries.
            request_report: Whether to request attestation report.
            report_path: Directory to store attestation reports.
            appraisal_path: Directory to store appraisal logs.
        """
        workflow_service = WorkflowService(uuid.UUID(workflow_uuid))

        deadline = time.time() + max_wait_seconds
        attempt = 1

        # Normalize request_report to boolean for consistency
        request_report_bool = bool(request_report) if request_report is not None else False

        while True:
            try:
                submit_kwargs = WorkflowSubmitOptions(
                    request_report=request_report_bool,
                    report_path=report_path,
                    appraisal_path=appraisal_path or ".",
                )

                response = workflow_service.submit(
                    {"prompt": prompt},
                    **submit_kwargs,
                )
                break
            except Exception as exc:
                error_text = str(exc)
                error_type = type(exc).__name__

                # Log detailed error information for debugging
                error_details = {
                    "attempt": attempt,
                    "error_type": error_type,
                    "error_message": error_text,
                    "request_report": request_report,
                    "time_remaining": int(deadline - time.time()),
                }
                allure.attach(
                    json.dumps(error_details, indent=2),
                    name=f"workflow_sdk_error_attempt_{attempt}",
                    attachment_type=allure.attachment_type.JSON,
                )

                if not self._is_retryable_error(error_text) or time.time() + retry_interval_seconds > deadline:
                    allure.attach(
                        f"Workflow invocation failed on attempt {attempt}: {error_type}: {error_text}",
                        name="workflow_sdk_failure",
                        attachment_type=allure.attachment_type.TEXT,
                    )
                    raise

                allure.attach(
                    f"Transient workflow invocation failure on attempt {attempt}: {error_text}\n"
                    f"Retrying in {retry_interval_seconds}s (deadline in {int(deadline - time.time())}s)",
                    name=f"workflow_sdk_retry_attempt_{attempt}",
                    attachment_type=allure.attachment_type.TEXT,
                )
                attempt += 1
                time.sleep(retry_interval_seconds)

        # Convert Appraisal object to dict for JSON serialization if present
        serializable_response = self._serialize_workflow_response(response)

        allure.attach(
            json.dumps(serializable_response, indent=2),
            name="workflow_sdk_response",
            attachment_type=allure.attachment_type.JSON,
        )
        return response

    @allure.step("Wait for workflow to be fully ready from URL")
    def wait_for_workflow_ready_from_url(
        self,
        workflow_url: str,
        status_timeout_seconds: int = 60,
        status_poll_interval: float = 2.0,
        readiness_max_wait_seconds: int = 60,
        readiness_retry_interval_seconds: float = 2.0,
        test_prompt: str = "How are you today?",
    ) -> str:
        """Extract workflow UUID from URL, wait for status, and verify readiness.

        This is a convenience method that combines:
        1. Extracting workflow UUID from the page URL
        2. Waiting for workflow to reach expected status (launching/running/live)
        3. Verifying workflow is ready to handle requests

        Args:
            workflow_url: The URL of the workflow page (e.g., .../workflow/{uuid}/canvas)
            status_timeout_seconds: Maximum time to wait for status change (default: 60)
            status_poll_interval: Interval between status checks (default: 2.0)
            readiness_max_wait_seconds: Maximum time to wait for readiness (default: 60)
            readiness_retry_interval_seconds: Delay between readiness retry attempts (default: 2.0)
            test_prompt: Test prompt to send for readiness verification (default: "test")

        Returns:
            The workflow UUID that was extracted and verified

        Raises:
            ValueError: If workflow UUID cannot be extracted from URL
            TimeoutError: If workflow doesn't reach expected status or become ready
        """
        # Extract workflow UUID from URL
        url_parts = workflow_url.split("/")
        try:
            workflow_index = url_parts.index("workflow")
            workflow_uuid = url_parts[workflow_index + 1]
        except ValueError, IndexError:
            workflow_uuid = url_parts[-2] if len(url_parts) >= 2 else url_parts[-1]

        if not workflow_uuid or workflow_uuid == "canvas":
            msg = f"Could not extract workflow UUID from URL: {workflow_url}"
            raise ValueError(msg)

        allure.attach(
            f"Extracted workflow UUID: {workflow_uuid} from URL: {workflow_url}",
            name="workflow_uuid_extraction",
            attachment_type=allure.attachment_type.TEXT,
        )

        # Wait for workflow to reach live/running state via API
        self.wait_for_status(
            workflow_uuid=workflow_uuid,
            expected_statuses=["launching", "running", "live"],
            timeout_seconds=status_timeout_seconds,
            poll_interval=status_poll_interval,
        )

        # Verify workflow is ready to handle requests by sending a test request
        self.verify_workflow_ready(
            workflow_uuid=workflow_uuid,
            max_wait_seconds=readiness_max_wait_seconds,
            retry_interval_seconds=readiness_retry_interval_seconds,
            test_prompt=test_prompt,
        )

        return workflow_uuid

    @allure.step("Verify workflow is ready to handle requests")
    def verify_workflow_ready(
        self,
        workflow_uuid: str,
        max_wait_seconds: int = 60,
        retry_interval_seconds: float = 2.0,
        test_prompt: str = "test",
    ) -> None:
        """Verify that a workflow is ready to handle requests by sending a test request.

        This method sends a test request to the workflow and retries on transient errors
        until the workflow responds successfully or the timeout is reached.

        Args:
            workflow_uuid: The UUID of the workflow to verify
            max_wait_seconds: Maximum time to wait for workflow to be ready (default: 60)
            retry_interval_seconds: Delay between retry attempts (default: 2.0)
            test_prompt: Test prompt to send to the workflow (default: "test")

        Raises:
            Exception: If the workflow is not ready after max_wait_seconds or a non-retryable error occurs
        """
        wf_service = WorkflowService(uuid.UUID(workflow_uuid))
        test_request = {"prompt": test_prompt}

        start_time = time.time()
        attempt = 1

        while time.time() - start_time < max_wait_seconds:
            try:
                response = wf_service.submit(inputs=test_request)
                response_payload = self._serialize_workflow_response(response)
                readiness_details = {"request": test_request, "response": response_payload}
                try:
                    attachment_body = json.dumps(readiness_details, indent=2)
                except TypeError:
                    # Fallback in case response contains non-serializable values
                    attachment_body = json.dumps(
                        {"request": test_request, "response": str(response_payload)},
                        indent=2,
                    )
                allure.attach(attachment_body, name="workflow_ready_response", attachment_type=allure.attachment_type.JSON)
                allure.attach(
                    f"Workflow {workflow_uuid} is ready and responding to requests (attempt {attempt})",
                    name="workflow_ready_verification",
                    attachment_type=allure.attachment_type.TEXT,
                )
            except Exception as e:
                error_str = str(e)
                # Check if it's a retryable error
                is_retryable = self._is_retryable_error(error_str)

                if is_retryable and time.time() - start_time < max_wait_seconds:
                    elapsed = int(time.time() - start_time)
                    remaining = int(max_wait_seconds - elapsed)
                    allure.attach(
                        f"Workflow not ready yet (attempt {attempt}), retrying... Elapsed: {elapsed}s, Remaining: {remaining}s. Error: {error_str[:100]}",
                        name=f"workflow_ready_retry_attempt_{attempt}",
                        attachment_type=allure.attachment_type.TEXT,
                    )
                    attempt += 1
                    time.sleep(retry_interval_seconds)
                    continue
                allure.attach(
                    f"Workflow readiness check failed after {attempt} attempt(s): {error_str}",
                    name="workflow_ready_failure",
                    attachment_type=allure.attachment_type.TEXT,
                )
                raise
            else:
                # Success - workflow is ready
                return

        # Timeout reached
        elapsed = int(time.time() - start_time)
        msg = f"Workflow {workflow_uuid} did not become ready within {max_wait_seconds}s after {attempt} attempt(s)"
        raise TimeoutError(
            msg,
        )

    @staticmethod
    def _is_retryable_error(error_text: str) -> bool:
        """Determine if an SDK invocation error is eligible for retry.

        Includes attestation-related errors that may be transient (e.g., report not ready yet).
        """
        normalized = (error_text or "").lower()
        return any(
            keyword in normalized
            for keyword in [
                "500",
                "503",
                "502",
                "504",
                "404",
                "ssl",
                "connection",
                "timeout",
                "timed out",
                "fail to fetch",
                "attestation report missing",  # May be transient - report might not be ready yet
                "attestation processing failed",  # May be transient
            ]
        )

    @staticmethod
    def _sanitize_payload(payload: dict[str, Any]) -> dict[str, Any]:
        """Mask sensitive fields in payloads before logging."""

        def mask(value: Any) -> Any:
            if isinstance(value, str):
                if len(value) <= 6:
                    return "*" * len(value)
                return f"{value[:3]}***{value[-3:]}"
            if isinstance(value, dict):
                return {k: mask(v) for k, v in value.items()}
            if isinstance(value, list):
                return [mask(item) for item in value]
            return value

        sanitized = {}
        for key, value in payload.items():
            if key in {"api_key", "apiKey"}:
                sanitized[key] = mask(value)
            else:
                sanitized[key] = mask(value)
        return sanitized

    @staticmethod
    def _serialize_workflow_response(response: dict[str, Any]) -> dict[str, Any]:
        """Convert SDK workflow responses (including appraisal) into serializable dict."""
        payload: dict[str, Any]
        payload = response.copy() if isinstance(response, dict) else {"raw_response": str(response)}

        if "__appraisal__" in payload:
            appraisal: Appraisal = cast("Appraisal", payload["__appraisal__"])
            payload["__appraisal__"] = asdict(appraisal)

        return payload
