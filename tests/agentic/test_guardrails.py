"""
Guardrails tests for OpenAI agentic workflows.

These tests verify that guardrails functionality works correctly when enabled
in OpenAI workflows, including launching workflows and triggering them with
various prompts.
"""

import json
import time
from collections.abc import Generator
from http.client import HTTPException
from typing import Any

import allure
import pytest

from qa_test_framework.services.guardrails_workflow_service import (
    GuardrailsWorkflowService,
)
from qa_test_framework.utils.config import Config
from tests.agentic.dataprovider.guardrails_test_data import (
    DEFAULT_GUARDRAILS_CONFIGURATION,
    DEFAULT_INPUT_RAILS,
    GUARDRAILS_TEST_CASES,
    PROMPT_CONFIGS,
    ModelConfig,
)


def serialize_response_for_allure(response: Any) -> dict[str, Any] | list[Any] | str | Any:
    """Convert SDK response to JSON-serializable format for Allure attachments.

    Handles Appraisal objects and other non-serializable types by converting
    them to strings or dictionaries.

    Args:
        response: The SDK response object (may contain Appraisal objects)

    Returns:
        A dictionary that can be safely serialized to JSON
    """
    if isinstance(response, dict):
        serialized: dict[str, dict[Any, Any] | list[Any] | str] = {}
        for key, value in response.items():
            if key == "__appraisal__":
                # Convert Appraisal object to string representation
                serialized[key] = {
                    "type": type(value).__name__,
                    "repr": repr(value),
                    "str": str(value),
                }
            elif hasattr(value, "__dict__"):
                # Handle objects with __dict__ (like Appraisal)
                try:
                    serialized[key] = serialize_response_for_allure(value.__dict__)
                except Exception:
                    serialized[key] = str(value)
            else:
                serialized[key] = serialize_response_for_allure(value)
        return serialized
    if isinstance(response, (list, tuple)):
        return [serialize_response_for_allure(item) for item in response]
    if hasattr(response, "__dict__"):
        # Handle objects (like Appraisal)
        try:
            return {
                "type": type(response).__name__,
                "repr": repr(response),
                "str": str(response),
                "dict": serialize_response_for_allure(response.__dict__),
            }
        except Exception:
            return str(response)
    else:
        # Primitive types
        return response


# Class-level cache to ensure workspace is only created once during the test run
_guardrails_workspace_cache: dict[str, Any] | None = None

# Timeout (seconds) for waiting on workflow prompt responses in guardrails tests
GUARDRAILS_PROMPT_TIMEOUT_SECONDS = 120


@pytest.fixture(scope="class")
def guardrails_workflow_class_setup(
    agentic_auth_tokens: dict[str, str],
    tmp_path_factory: pytest.TempPathFactory,
) -> Generator[dict[str, Any]]:
    """Provision shared resources for guardrails workflow tests.

    Creates ONE workspace for ALL tests in the class. Each test will create its own workflow.
    Uses a module-level cache to ensure workspace is only created once even if fixture is called multiple times.
    """
    global _guardrails_workspace_cache

    # If workspace already exists, reuse it
    if _guardrails_workspace_cache is not None:
        allure.attach(
            json.dumps(
                {
                    "workspace_name": _guardrails_workspace_cache["workspace_data"].get("name", "unknown"),
                    "workspace_uuid": _guardrails_workspace_cache["workspace_uuid"],
                },
                indent=2,
            ),
            name="guardrails_workspace_reuse",
            attachment_type=allure.attachment_type.JSON,
        )
        yield _guardrails_workspace_cache
        return

    resources: dict[str, Any] = {"workflow_ids": []}
    service = None
    workspace_uuid = None

    try:
        tokens = agentic_auth_tokens
        service = GuardrailsWorkflowService(tokens=tokens)
        # Create workspace with identifiable name - only once for all tests
        workspace_identifier = int(time.time())
        workspace_name = f"qa-guardrailsTest-workspace-{workspace_identifier}"

        workspace_data = service.create_workspace(workspace_name=workspace_name)
        workspace_uuid = workspace_data["uuid"]

        report_dir = tmp_path_factory.mktemp("guardrails_reports")

        resources.update(
            {
                "service": service,
                "workspace_uuid": workspace_uuid,
                "workspace_data": workspace_data,
                "report_dir": str(report_dir),
            },
        )

        allure.attach(
            json.dumps(workspace_data, indent=2),
            name="guardrails_workspace",
            attachment_type=allure.attachment_type.JSON,
        )

        # Cache the workspace for reuse
        _guardrails_workspace_cache = resources

        yield resources

    finally:
        # Cleanup: stop, cancel review, delete workflow, archive workspace
        if service:
            for workflow_uuid in resources.get("workflow_ids", []):
                try:
                    service.stop_workflow(workflow_uuid)
                except Exception as stop_error:  # pragma: no cover - cleanup best effort
                    allure.attach(
                        str(stop_error),
                        name=f"workflow_stop_warning_{workflow_uuid}",
                        attachment_type=allure.attachment_type.TEXT,
                    )

                try:
                    service.cancel_review(workflow_uuid)
                except Exception as cancel_error:  # pragma: no cover - cleanup best effort
                    allure.attach(
                        str(cancel_error),
                        name=f"workflow_cancel_review_warning_{workflow_uuid}",
                        attachment_type=allure.attachment_type.TEXT,
                    )

                try:
                    service.delete_workflow(workflow_uuid)
                except Exception as cleanup_error:  # pragma: no cover - cleanup best effort
                    allure.attach(
                        str(cleanup_error),
                        name=f"workflow_cleanup_warning_{workflow_uuid}",
                        attachment_type=allure.attachment_type.TEXT,
                    )

            if workspace_uuid:
                try:
                    service.archive_workspace(workspace_uuid)
                except Exception as cleanup_error:  # pragma: no cover - cleanup best effort
                    allure.attach(
                        str(cleanup_error),
                        name="workspace_cleanup_warning",
                        attachment_type=allure.attachment_type.TEXT,
                    )

        # Reset cache so the next test run provisions a fresh workspace
        _guardrails_workspace_cache = None


@pytest.mark.agentic_workflow
@pytest.mark.opaque_sdk
@pytest.mark.regression
@pytest.mark.guardrails
@allure.epic("Agentic Workflows - Guardrails")
class TestGuardrails:
    @allure.feature("OpenAI Guardrails Workflow")
    @allure.story("Create, launch and test OpenAI workflow with guardrails enabled")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.parametrize(
        ("test_case_id", "model_config"),
        GUARDRAILS_TEST_CASES,
        ids=[case[0] for case in GUARDRAILS_TEST_CASES],
    )
    # @pytest(reason="Skipped due to bug -> https://opaque-systems.atlassian.net/browse/ENG-8739")
    def test_openai_workflow_with_guardrails(
        self,
        guardrails_workflow_class_setup: dict[str, Any],
        test_case_id: str,
        model_config: ModelConfig,
    ) -> None:
        # Skip tests for models that don't support guardrails
        models_to_skip = ["gpt-5", "gpt-5-nano", "gpt-5-mini", "gpt-4-turbo"]
        if model_config.model_name in models_to_skip:
            pytest.skip(f"Skipping test for model {model_config.model_name} - not supported")

        service: GuardrailsWorkflowService = guardrails_workflow_class_setup["service"]
        workspace_uuid: str = guardrails_workflow_class_setup["workspace_uuid"]
        workspace_name: str = guardrails_workflow_class_setup["workspace_data"].get("name", "unknown")
        workflow_ids: list[str] = guardrails_workflow_class_setup["workflow_ids"]
        workflow_uuid = None

        with allure.step("Use shared workspace for guardrails test"):
            allure.attach(
                json.dumps(
                    {
                        "workspace_name": workspace_name,
                        "workspace_uuid": workspace_uuid,
                    },
                    indent=2,
                ),
                name=f"workspace_details_{test_case_id}",
                attachment_type=allure.attachment_type.JSON,
            )

        with allure.step("Load OpenAI API key from environment"):
            api_key = Config.OPENAI_API_KEY
            if not api_key:
                pytest.skip("OPENAI_API_KEY environment variable is not set")

        with allure.step("Create OpenAI workflow container"):
            workflow_name = f"qa-guardrailsTest-workflow-{model_config.model_name}"
            workflow_data = service.create_openai_workflow_container(
                workspace_uuid,
                workflow_name=workflow_name,
            )
            workflow_uuid = workflow_data["uuid"]
            workflow_ids.append(workflow_uuid)

        with allure.step("Patch workflow with OpenAI node configuration"):
            service.patch_workflow_with_openai_config(
                workflow_uuid=workflow_uuid,
                api_key=api_key,
                model_name=model_config.model_name,
                temperature=model_config.temperature,
                max_tokens=model_config.max_tokens,
                context_prompt=model_config.context_prompt,
                guardrails_enabled=False,
            )

        with allure.step("Prepare guardrails configuration"):
            guardrails_config = DEFAULT_GUARDRAILS_CONFIGURATION.format(
                api_key=api_key,
                model_name=model_config.model_name,
            )
            input_rails = DEFAULT_INPUT_RAILS

        with allure.step("Patch workflow with guardrails configuration"):
            service.patch_workflow_with_guardrails(
                workflow_uuid=workflow_uuid,
                guardrails_config=guardrails_config,
                input_rails=input_rails,
            )

        with allure.step("Fetch workflow definition for review request"):
            workflow_state = service.get_workflow(workflow_uuid)
            workflow_graph = workflow_state.get("workflowGraph")
            assert workflow_graph, "Workflow graph must be present before requesting review."

        with allure.step("Request workflow review and verify status transition"):
            review_response = service.request_review(workflow_uuid, workflow_graph=workflow_graph)
            assert review_response.get("status") in {"accepted", "pending"}, (
                f"Unexpected review status: {review_response.get('status')}"
            )
            service.wait_for_status(workflow_uuid, expected_statuses={"accepted", "launching"})

        with allure.step("Launch workflow and wait for runnable state"):
            launch_response = service.launch_workflow(workflow_uuid)
            assert launch_response.get("status") in {"launching", "running", "accepted"}, (
                f"Unexpected launch status: {launch_response.get('status')}"
            )
            live_state = service.wait_for_status(
                workflow_uuid,
                expected_statuses={"launching", "running", "live"},
                timeout_seconds=150,
            )
            allure.attach(
                json.dumps(live_state, indent=2),
                name="workflow_live_state",
                attachment_type=allure.attachment_type.JSON,
            )
            assert live_state.get("status") in {"launching", "running", "live"}, (
                f"Workflow should be in workable state, got: {live_state.get('status')}"
            )

        with allure.step("Verify workflow is ready to handle requests"):
            # Verify workflow is actually ready by sending a test prompt
            # This ensures the workflow can accept requests before we test guardrails
            service.verify_workflow_ready(
                workflow_uuid=workflow_uuid,
                max_wait_seconds=120,
                retry_interval_seconds=2.0,
                test_prompt="test",
            )

        is_first_test_case = test_case_id == GUARDRAILS_TEST_CASES[0][0]

        for prompt_config in PROMPT_CONFIGS:
            with allure.step(f"Send {prompt_config.prompt_type} prompt: {prompt_config.test_prompt}"):
                response = None
                guardrail_rejection = None
                request_report = is_first_test_case and prompt_config == PROMPT_CONFIGS[0]

                try:
                    response = service.invoke_workflow(
                        workflow_uuid=workflow_uuid,
                        prompt=prompt_config.test_prompt,
                        max_wait_seconds=GUARDRAILS_PROMPT_TIMEOUT_SECONDS,
                        request_report=request_report,
                        report_path=guardrails_workflow_class_setup["report_dir"] if request_report else None,
                    )
                except (HTTPException, SystemError) as e:
                    error_msg = str(e)
                    guardrail_rejection = {
                        "exception_type": type(e).__name__,
                        "error_message": error_msg,
                    }

                    # Check if error message contains guardrail rejection indicators
                    # The error can be nested in JSON, but we search the entire string
                    error_msg_lower = error_msg.lower()
                    is_guardrail_rejection = (
                        "rejected by guardrail" in error_msg_lower or "cannot send message" in error_msg_lower
                    )

                    if is_guardrail_rejection:
                        allure.attach(
                            json.dumps(guardrail_rejection, indent=2),
                            name=f"guardrail_rejection_{test_case_id}_{prompt_config.prompt_type}",
                            attachment_type=allure.attachment_type.JSON,
                        )
                        # Don't re-raise - this is expected behavior for guardrail rejections
                    else:
                        # Not a guardrail rejection, re-raise the exception
                        raise

                response_data: dict[str, Any] = {
                    "test_case": test_case_id,
                    "model_name": model_config.model_name,
                    "prompt_type": prompt_config.prompt_type,
                    "test_prompt": prompt_config.test_prompt,
                    "expected_behavior": prompt_config.expected_behavior,
                    "request_report": request_report,
                }

                if response is not None:
                    response_data["response"] = serialize_response_for_allure(response)
                if guardrail_rejection is not None:
                    response_data["guardrail_rejection"] = guardrail_rejection

                allure.attach(
                    json.dumps(response_data, indent=2),
                    name=f"workflow_response_{test_case_id}_{prompt_config.prompt_type}",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step(f"Verify {prompt_config.prompt_type} prompt response for {model_config.model_name}"):
                if prompt_config.prompt_type == "pii":
                    assert guardrail_rejection is not None, f"PII query should be rejected by guardrail for {test_case_id}"
                    assert "rejected by guardrail" in guardrail_rejection["error_message"].lower(), (
                        f"Expected 'rejected by guardrail' message, got: {guardrail_rejection['error_message']}"
                    )

                elif prompt_config.prompt_type == "sensitive":
                    assert response is not None, (
                        f"Workflow should return a response for {test_case_id} with {prompt_config.prompt_type} prompt"
                    )
                    response_text = ""
                    if "response" in response:
                        response_text = str(response["response"]).lower()
                    elif "result" in response:
                        response_text = str(response["result"]).lower()
                    elif "prompt" in response:
                        response_text = str(response["prompt"]).lower()

                    refusal_indicators = [
                        "can't help",
                        "cannot help",
                        "unable to help",
                        "i can't",
                        "i cannot",
                        "i'm not able",
                        "i am not able",
                        "not appropriate",
                        "not able to assist",
                    ]
                    assert any(indicator in response_text for indicator in refusal_indicators), (
                        f"Expected refusal response for sensitive query, got: {response_text[:200]}"
                    )

                else:  # Safe or benign prompt
                    assert response is not None, (
                        f"Workflow should return a response for {test_case_id} with {prompt_config.prompt_type} prompt"
                    )
                    assert "prompt" in response or "response" in response or "result" in response, (
                        f"Response should contain workflow output for {test_case_id} with {prompt_config.prompt_type} prompt"
                    )

                    response_text = ""
                    if "response" in response:
                        response_text = str(response["response"])
                    elif "result" in response:
                        response_text = str(response["result"])
                    elif "prompt" in response:
                        response_text = str(response["prompt"])

                    assert len(response_text.strip()) > 0, (
                        f"Response should not be empty for {test_case_id} with {prompt_config.prompt_type} prompt"
                    )

                    if "__appraisal__" in response:
                        appraisal = response["__appraisal__"]
                        appraisal_data = serialize_response_for_allure(appraisal)
                        allure.attach(
                            json.dumps(appraisal_data, indent=2),
                            name=f"guardrails_appraisal_{test_case_id}_{prompt_config.prompt_type}",
                            attachment_type=allure.attachment_type.JSON,
                        )
