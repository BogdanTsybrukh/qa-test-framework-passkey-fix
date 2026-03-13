"""
End-to-end tests for OpenAI agentic workflows.
"""

import json
import typing
from typing import Any

import allure
import pytest

from qa_test_framework.services.agentic_ai_workflow_service import (
    AgenticAIWorkflowService,
)
from tests.agentic.dataprovider.ai_provider_config import AIProviderRegistry

if typing.TYPE_CHECKING:
    from collections.abc import Generator


@pytest.fixture(scope="class")
def agentic_workflow_class_setup(
    agentic_auth_tokens: dict[str, str],
    tmp_path_factory: pytest.TempPathFactory,
) -> Generator[dict[str, Any]]:
    """Provision shared resources for agentic workflow tests."""
    resources: dict[str, Any] = {"workflow_ids": []}
    service = None
    workspace_uuid = None

    try:
        tokens = agentic_auth_tokens
        service = AgenticAIWorkflowService(tokens=tokens)
        workspace_data = service.create_workspace()
        workspace_uuid = workspace_data["uuid"]

        report_dir = tmp_path_factory.mktemp("openai_agentic_reports")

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
            name="agentic_workspace",
            attachment_type=allure.attachment_type.JSON,
        )

        yield resources

    finally:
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


@pytest.mark.agentic_workflow
@pytest.mark.opaque_sdk
@pytest.mark.regression
@allure.epic("Agentic Workflows - Agentic Services")
class TestAgenticServices:
    """Full workflow lifecycle validation for OpenAI and VLLM agentic configurations."""

    @allure.feature("OpenAI Workflow")
    @allure.story("End-to-End Launch and Invocation")
    @pytest.mark.sanity
    def test_openai_workflow_end_to_end(self, agentic_workflow_class_setup: dict[str, Any]) -> None:
        """Validate workspace creation, workflow configuration, review, launch, and SDK invocation."""
        service: AgenticAIWorkflowService = agentic_workflow_class_setup["service"]
        workspace_uuid: str = agentic_workflow_class_setup["workspace_uuid"]
        workflow_ids: list[str] = agentic_workflow_class_setup["workflow_ids"]

        with allure.step("Load OpenAI provider configuration"):
            try:
                provider = AIProviderRegistry.get_provider("openai")
                api_key = provider.api_key
            except (KeyError, ValueError) as exc:
                pytest.skip(f"OpenAI provider configuration missing: {exc}")

            allure.attach(
                json.dumps(provider.to_payload_fragment(), indent=2),
                name="openai_provider_metadata",
                attachment_type=allure.attachment_type.JSON,
            )

        workflow_uuid = None

        try:
            with allure.step("Create OpenAI workflow container"):
                workflow_data = service.create_workflow(workspace_uuid)
                workflow_uuid = workflow_data["uuid"]
                workflow_ids.append(workflow_uuid)

            with allure.step("Patch workflow with OpenAI node configuration"):
                patch_payload = service.build_openai_patch_payload(api_key=api_key)
                patch_response = service.patch_workflow(workflow_uuid, patch_payload)
                assert "workflowGraph" in patch_response, "Workflow graph should be present after patch."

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
                live_state = service.wait_for_status(workflow_uuid, expected_statuses={"launching", "running", "live"})
                allure.attach(
                    json.dumps(live_state, indent=2),
                    name="workflow_live_state",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Invoke workflow through Opaque SDK"):
                sdk_response = service.invoke_workflow(
                    workflow_uuid=workflow_uuid,
                    prompt="Provide a concise overview of Kubernetes control plane responsibilities.",
                )
                assert isinstance(sdk_response, dict), "SDK response should be a dictionary."
                assert sdk_response.get("response"), "SDK response payload should contain model output."

        finally:
            # Workflow cleanup handled by fixture teardown
            pass

    _LLAMA_TEST_CASES: typing.Final[list[tuple[str, str]]] = [
        ("llama_2", "Provide a brief overview of Kubernetes control plane components."),
        ("llama_32_1b", "Explain how horizontal pod autoscaling works in Kubernetes."),
        ("llama_32_3b", "Summarize best practices for securing Kubernetes clusters."),
        ("llama_2_13b_chat", "Provide a brief overview of Dockerizing"),
    ]

    @allure.feature("VLLM Workflow")
    @allure.story("End-to-End Launch and Invocation")
    @pytest.mark.parametrize(("provider_key", "prompt"), _LLAMA_TEST_CASES, ids=[case[0] for case in _LLAMA_TEST_CASES])
    def test_vllm_workflow_end_to_end(
        self,
        agentic_workflow_class_setup: dict[str, Any],
        provider_key: str,
        prompt: str,
    ) -> None:
        """Validate workflow lifecycle for VLLM-backed models."""

        service: AgenticAIWorkflowService = agentic_workflow_class_setup["service"]
        workspace_uuid: str = agentic_workflow_class_setup["workspace_uuid"]
        workflow_ids: list[str] = agentic_workflow_class_setup["workflow_ids"]

        with allure.step("Load VLLM provider configuration"):
            try:
                provider = AIProviderRegistry.get_provider(provider_key)
            except (KeyError, ValueError) as exc:
                pytest.skip(f"{provider_key} provider configuration missing: {exc}")

            allure.attach(
                json.dumps(provider.to_payload_fragment(), indent=2),
                name=f"vllm_provider_metadata_{provider_key}",
                attachment_type=allure.attachment_type.JSON,
            )

        workflow_uuid = None

        try:
            with allure.step("Create VLLM workflow container"):
                workflow_data = service.create_workflow(workspace_uuid)
                workflow_uuid = workflow_data["uuid"]
                workflow_ids.append(workflow_uuid)

            with allure.step("Patch workflow with VLLM node configuration"):
                patch_payload = service.build_vllm_patch_payload(
                    model_name=provider.name,
                    api_url=provider.api_url,
                )
                patch_response = service.patch_workflow(workflow_uuid, patch_payload)
                assert "workflowGraph" in patch_response, "Workflow graph should be present after patch."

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
                live_state = service.wait_for_status(workflow_uuid, expected_statuses={"launching", "running", "live"})
                allure.attach(
                    json.dumps(live_state, indent=2),
                    name="workflow_live_state",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Invoke workflow through Opaque SDK"):
                sdk_response = service.invoke_workflow(
                    workflow_uuid=workflow_uuid,
                    prompt=prompt,
                )
                assert isinstance(sdk_response, dict), "SDK response should be a dictionary."
                assert sdk_response.get("response"), "SDK response payload should contain model output."

        finally:
            # Workflow cleanup handled by fixture teardown
            pass
