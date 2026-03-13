"""
Helper service for managing redaction workflow tests.
Provides common setup, validation, and cleanup functionality.
"""

import http.client
import json
import time
import uuid
from typing import Any

import allure
import requests
from opaque.workflow import WorkflowService

from qa_test_framework.services.redaction_test_data_manager import (
    RedactionTestDataManager,
)
from qa_test_framework.services.redaction_workflow_service import (
    RedactionWorkflowService,
)


class RedactionTestHelper:
    """Helper class for redaction workflow test operations."""

    @staticmethod
    def setup_redaction_service(tokens: dict[str, Any]) -> RedactionWorkflowService:
        """Instantiate a redaction workflow service using login tokens.

        Args:
            tokens: Authentication tokens retrieved from a logged in browser session.

        Returns:
            Configured RedactionWorkflowService instance.
        """
        if not tokens:
            msg = "Opaque authentication tokens are required to initialize the redaction service"
            raise ValueError(msg)

        allure.attach(
            f"Initializing redaction workflow service with tokens: {list(tokens.keys())}",
            name="redaction_service_tokens",
            attachment_type=allure.attachment_type.TEXT,
        )

        return RedactionWorkflowService(tokens=tokens)

    @staticmethod
    def extract_final_text(response: dict[str, Any]) -> str:
        """Extract the final text result from workflow response.

        Args:
            response: Workflow response dictionary

        Returns:
            Extracted text string
        """
        if isinstance(response, dict):
            # Try common response keys
            for key in ["text", "results", "response", "redacted", "unredacted"]:
                if key in response:
                    result = response[key]
                    if isinstance(result, list) and len(result) > 0:
                        return str(result[0])
                    if isinstance(result, str):
                        return result

        return str(response) if response else ""

    @staticmethod
    def cleanup_resources(
        redaction_service: RedactionWorkflowService,
        workflow_uuid: str | None = None,
        workspace_uuid: str | None = None,
    ) -> None:
        """Clean up test resources.

        Args:
            redaction_service: Service instance for cleanup operations
            workflow_uuid: UUID of workflow to clean up (optional)
            workspace_uuid: UUID of workspace to clean up (optional)
        """
        with allure.step("Cleanup test resources"):
            cleanup_errors = []

            # Clean up workflow resources
            if workflow_uuid:
                try:
                    redaction_service.stop_workflow(workflow_uuid)
                except Exception as e:
                    cleanup_errors.append(f"Stop workflow error: {e!s}")

                try:
                    redaction_service.cancel_workflow_review(workflow_uuid)
                except Exception as e:
                    cleanup_errors.append(f"Cancel review error: {e!s}")

                try:
                    redaction_service.delete_workflow(workflow_uuid)
                except Exception as e:
                    cleanup_errors.append(f"Delete workflow error: {e!s}")

            # Clean up workspace resources
            if workspace_uuid:
                try:
                    # Archive workspace (no deletion, as per API requirements)
                    redaction_service.archive_workspace(workspace_uuid)
                    print(f"[INFO] Archived workspace: {workspace_uuid}")
                except Exception as e:
                    cleanup_errors.append(f"Archive workspace error: {e!s}")

            # Attach cleanup warnings if any occurred
            if cleanup_errors:
                allure.attach(
                    "\n".join(cleanup_errors),
                    name="cleanup_warnings",
                    attachment_type=allure.attachment_type.TEXT,
                )

    @staticmethod
    def validate_redaction_success(
        validation_results: RedactionTestDataManager.ValidationResults,
        expected_patterns: list[str] | None = None,
    ) -> None:
        """Validate that redaction was successful with proper assertions.

        Args:
            validation_results: Results from RedactionTestDataManager validation
            expected_patterns: Optional list of patterns that should be redacted

        Raises:
            AssertionError: If validation fails
        """
        assert validation_results.is_valid_response, "Should receive valid redaction response"
        assert validation_results.has_redacted_content, "Should contain redacted content"
        assert validation_results.expected_patterns_redacted, (
            f"Expected patterns should be redacted. Validation details: {validation_results}"
        )

        if expected_patterns:
            RedactionTestHelper._log_redaction_details(validation_results, expected_patterns)

    @staticmethod
    def _log_redaction_details(
        validation_results: RedactionTestDataManager.ValidationResults,
        expected_patterns: list[str],
    ) -> None:
        """Log detailed redaction information for debugging.

        Args:
            validation_results: Validation results dictionary
            expected_patterns: List of expected patterns
        """
        # Check which patterns are still visible (not redacted)
        text_to_check = validation_results.redacted_text

        original_patterns_found = [pattern for pattern in expected_patterns if pattern in text_to_check]

        if original_patterns_found:
            allure.attach(
                f"REDACTION ISSUE: These patterns were not redacted: {original_patterns_found}\nText after redaction: {text_to_check}",
                name="redaction_failure_details",
                attachment_type=allure.attachment_type.TEXT,
            )

    @staticmethod
    def create_test_workflow(
        redaction_service: RedactionWorkflowService,
        workspace_uuid: str,
        workflow_type: str = "simple",
        regex_patterns: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """Create and configure a test workflow.

        Args:
            redaction_service: Service instance
            workspace_uuid: UUID of workspace to create workflow in
            workflow_type: Type of workflow ("simple", "roundtrip", or "multi_pattern")
            regex_patterns: Optional list of regex patterns for multi-pattern workflows

        Returns:
            Workflow data dictionary
        """
        with allure.step(f"Create {workflow_type} redaction workflow"):
            workflow_data = redaction_service.create_workflow(
                workspace_uuid=workspace_uuid,
                workflow_type=workflow_type,
                regex_patterns=regex_patterns,
            )

            allure.attach(
                json.dumps(workflow_data, indent=2),
                name="created_workflow",
                attachment_type=allure.attachment_type.JSON,
            )

            return workflow_data

    @staticmethod
    def launch_and_wait_for_workflow(redaction_service: RedactionWorkflowService, workflow_uuid: str) -> dict[str, Any]:
        """Launch workflow and wait for it to become live, then verify it's ready to handle requests.

        Args:
            redaction_service: Service instance
            workflow_uuid: UUID of workflow to launch

        Returns:
            Live workflow data
        """
        with allure.step("Launch workflow and wait for live status"):
            # Request review and launch
            redaction_service.request_workflow_review(workflow_uuid)
            launch_data = redaction_service.launch_workflow(workflow_uuid)

            allure.attach(
                json.dumps(launch_data, indent=2),
                name="launched_workflow",
                attachment_type=allure.attachment_type.JSON,
            )

            # Wait for workflow to become live
            live_workflow_data = redaction_service.wait_for_workflow_live(workflow_uuid)

            allure.attach(
                json.dumps(live_workflow_data, indent=2),
                name="live_workflow_data",
                attachment_type=allure.attachment_type.JSON,
            )

        with allure.step("Verify workflow is ready to handle requests"):
            # Test workflow readiness with actual redaction request

            workflow_service = WorkflowService(workflow_uuid=uuid.UUID(workflow_uuid))
            test_redact_request = {"redact": ["test"]}

            # Retry for up to 120 seconds until we get a successful response
            max_retry_time = 120
            retry_interval = 2
            start_time = time.time()

            while time.time() - start_time < max_retry_time:
                try:
                    workflow_service.submit(inputs=test_redact_request)

                    # If we get here without exception, the workflow is ready
                    allure.attach(
                        "Workflow is ready and responding to requests",
                        name="workflow_readiness_confirmed",
                        attachment_type=allure.attachment_type.TEXT,
                    )
                    break

                except (http.client.HTTPException, requests.ConnectionError, Exception) as e:
                    error_str = str(e)

                    # Check if it's a retryable error (500, 503, SSL, 404)
                    is_retryable = (
                        "500" in error_str
                        or "503" in error_str
                        or "502" in error_str
                        or "404" in error_str
                        or "SSL" in error_str.upper()
                        or "connection" in error_str.lower()
                    )

                    if is_retryable and time.time() - start_time < max_retry_time:
                        elapsed = int(time.time() - start_time)
                        allure.attach(
                            f"Workflow not ready yet (attempt after {elapsed}s): {error_str}\nRetrying in {retry_interval}s...",
                            name=f"workflow_readiness_retry_{elapsed}s",
                            attachment_type=allure.attachment_type.TEXT,
                        )
                        time.sleep(retry_interval)
                        continue
                    # Non-retryable error or timeout reached
                    elapsed = int(time.time() - start_time)
                    allure.attach(
                        f"Workflow readiness check failed after {elapsed}s: {error_str}",
                        name="workflow_readiness_failed",
                        attachment_type=allure.attachment_type.TEXT,
                    )
                    if elapsed >= max_retry_time:
                        msg = f"Workflow was not ready after {max_retry_time}s of retries"
                        raise TimeoutError(msg) from e
                    raise
            else:
                # Loop completed without break (timeout)
                msg = f"Workflow was not ready after {max_retry_time}s of retries"
                raise TimeoutError(msg)

            return live_workflow_data

    @staticmethod
    def wait_for_workflow_status(
        redaction_service: RedactionWorkflowService,
        workflow_uuid: str,
        desired_status: str,
        timeout_seconds: int = 30,
        poll_interval: int = 1,
        timeout: int | None = None,
    ) -> str:
        """Poll a workflow until it reaches the desired status or times out."""
        with allure.step(f"Wait for workflow {workflow_uuid} to reach '{desired_status}'"):
            start = time.time()
            effective_timeout = timeout if timeout is not None else timeout_seconds
            last_status: str = "unknown"

            while time.time() - start <= effective_timeout:
                resp = redaction_service.make_request("GET", f"workflow/{workflow_uuid}")
                resp.raise_for_status()
                raw_status = resp.json().get("status", "unknown")
                last_status = str(raw_status) if raw_status is not None else "unknown"

                if last_status == desired_status:
                    allure.attach(
                        json.dumps({"status": last_status, "waited_seconds": round(time.time() - start, 2)}, indent=2),
                        name="workflow_status_wait_result",
                        attachment_type=allure.attachment_type.JSON,
                    )
                    return last_status

                time.sleep(poll_interval)

            msg = f"Workflow did not reach '{desired_status}' within {effective_timeout}s (last status: {last_status})"
            raise AssertionError(
                msg,
            )
