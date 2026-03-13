"""Execution-context mapping validation for MCP tools."""

from __future__ import annotations

import json
import time
from collections.abc import Generator
from dataclasses import dataclass
from typing import Any

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.workflow_page import WorkflowPage
from qa_test_framework.services.agentic_ai_workflow_service import (
    AgenticAIWorkflowService,
)
from tests.agentic.dataprovider.context_mapping_data import (
    CONTEXT_MAPPING_INJECTION_CASE,
    CONTEXT_MAPPING_RBAC_EMPLOYEE_CASE,
    WORKFLOW_NAME_PREFIX,
    WORKSPACE_NAME_PREFIX,
    ContextMappingCase,
    ContextMappingWorkflowDefinition,
    build_context_mapping_workflow_payload,
)
from tests.agentic.dataprovider.scbx_flow_data import (
    resolve_azure_ai_retriever_api_key,
    resolve_azure_llm_service_api_key,
    resolve_postgres_db_password,
)


@dataclass(frozen=True)
class ContextMappingWorkflowContext:
    """Shared workflow metadata for the execution-context mapping test."""

    service: AgenticAIWorkflowService
    workspace_uuid: str
    workspace_name: str
    workflow_uuid: str
    workflow_name: str
    agent_instance_id: str
    mcp_instance_id: str


@pytest.fixture(scope="class")
def context_mapping_class_setup(
    authenticated_session: dict[str, Any],
) -> Generator[ContextMappingWorkflowContext]:
    """Create one context-mapping workspace/workflow for the whole class, then clean up once."""

    service: AgenticAIWorkflowService | None = None
    workspace_uuid: str | None = None
    workflow_uuid: str | None = None

    try:
        browser_context = authenticated_session["context"]
        cookies = browser_context.cookies()
        tokens: dict[str, str] = {}
        for cookie in cookies:
            if cookie["name"] == "refreshTokenCookie":
                tokens["refreshTokenCookie"] = cookie["value"]
            elif cookie["name"] == "sessionTokenCookie":
                tokens["sessionTokenCookie"] = cookie["value"]
            elif cookie["name"] == "userIdentitySecret":
                tokens["userIdentitySecret"] = cookie["value"]

        service = AgenticAIWorkflowService(tokens=tokens)

        workspace_name = f"{WORKSPACE_NAME_PREFIX}-{int(time.time())}"
        workflow_name = f"{WORKFLOW_NAME_PREFIX}-{int(time.time())}"

        with allure.step("Create context-mapping workspace"):
            workspace_data = service.create_workspace(workspace_name=workspace_name)
            workspace_uuid = workspace_data["uuid"]

        with allure.step("Create context-mapping workflow container"):
            workflow_data = service.create_workflow(
                workspace_uuid=workspace_uuid,
                workflow_name=workflow_name,
            )
            workflow_uuid = workflow_data["uuid"]

        with allure.step("Patch workflow with context-mapping graph and MCP configuration"):
            workflow_definition: ContextMappingWorkflowDefinition = build_context_mapping_workflow_payload(
                llm_service_api_key=resolve_azure_llm_service_api_key(),
                azure_ai_retriever_api_key=resolve_azure_ai_retriever_api_key(),
                postgres_db_password=resolve_postgres_db_password(),
            )
            patch_response = service.patch_workflow(workflow_uuid, workflow_definition.workflow_payload)
            assert "workflowGraph" in patch_response, "Context-mapping workflow patch failed"

        with allure.step("Request review and launch context-mapping workflow"):
            workflow_state = service.get_workflow(workflow_uuid)
            workflow_graph = workflow_state.get("workflowGraph")
            assert workflow_graph, "Workflow graph missing before review"

            review_response = service.request_review(workflow_uuid, workflow_graph=workflow_graph)
            assert review_response.get("status") in {"accepted", "pending"}, (
                f"Unexpected review status: {review_response.get('status')}"
            )

            service.wait_for_status(workflow_uuid, expected_statuses={"accepted", "launching"})

            launch_response = service.launch_workflow(workflow_uuid)
            assert launch_response.get("status") in {"launching", "running", "accepted"}, (
                f"Unexpected launch status: {launch_response.get('status')}"
            )

            live_state = service.wait_for_status(
                workflow_uuid,
                expected_statuses={"launching", "running", "live"},
                timeout_seconds=180,
            )
            allure.attach(
                json.dumps(live_state, indent=2),
                name="context_mapping_workflow_live_state",
                attachment_type=allure.attachment_type.JSON,
            )

        with allure.step("Wait for context-mapping workflow to be ready through SDK invocation"):
            smoke_response = service.invoke_workflow(
                workflow_uuid=workflow_uuid,
                prompt="Say READY in one short sentence.",
                max_wait_seconds=120,
                retry_interval_seconds=2.0,
            )
            assert smoke_response.get("output") or smoke_response.get("response"), (
                "Context-mapping workflow smoke response is empty"
            )

        context = ContextMappingWorkflowContext(
            service=service,
            workspace_uuid=workspace_uuid,
            workspace_name=workspace_name,
            workflow_uuid=workflow_uuid,
            workflow_name=workflow_name,
            agent_instance_id=workflow_definition.agent_instance_id,
            mcp_instance_id=workflow_definition.mcp_instance_id,
        )

        allure.attach(
            json.dumps(
                {
                    "workspace_uuid": workspace_uuid,
                    "workspace_name": workspace_name,
                    "workflow_uuid": workflow_uuid,
                    "workflow_name": workflow_name,
                    "agent_instance_id": workflow_definition.agent_instance_id,
                    "mcp_instance_id": workflow_definition.mcp_instance_id,
                },
                indent=2,
            ),
            name="context_mapping_shared_context",
            attachment_type=allure.attachment_type.JSON,
        )

        yield context

    finally:
        if service and workflow_uuid:
            try:
                service.stop_workflow(workflow_uuid)
            except Exception as stop_error:  # pragma: no cover - cleanup best effort
                allure.attach(
                    str(stop_error),
                    name=f"context_mapping_workflow_stop_warning_{workflow_uuid}",
                    attachment_type=allure.attachment_type.TEXT,
                )

            try:
                service.cancel_review(workflow_uuid)
            except Exception as cancel_error:  # pragma: no cover - cleanup best effort
                allure.attach(
                    str(cancel_error),
                    name=f"context_mapping_workflow_cancel_review_warning_{workflow_uuid}",
                    attachment_type=allure.attachment_type.TEXT,
                )

            try:
                service.delete_workflow(workflow_uuid)
            except Exception as workflow_delete_error:  # pragma: no cover - cleanup best effort
                allure.attach(
                    str(workflow_delete_error),
                    name=f"context_mapping_workflow_delete_warning_{workflow_uuid}",
                    attachment_type=allure.attachment_type.TEXT,
                )

        if service and workspace_uuid:
            try:
                service.archive_workspace(workspace_uuid)
            except Exception as workspace_archive_error:  # pragma: no cover - cleanup best effort
                allure.attach(
                    str(workspace_archive_error),
                    name=f"context_mapping_workspace_archive_warning_{workspace_uuid}",
                    attachment_type=allure.attachment_type.TEXT,
                )


@pytest.mark.agentic_workflow
@pytest.mark.opaque_sdk
@pytest.mark.regression
@pytest.mark.ui
@allure.epic("Agentic Workflows - Context Mapping")
class TestContextMapping:
    """Validate MCP execution_context injection from request context."""

    def _open_execution_page(
        self,
        workflow_context: ContextMappingWorkflowContext,
        authenticated_page: Page,
    ) -> WorkflowPage:
        workflow_page = WorkflowPage(authenticated_page)
        current_base_url = authenticated_page.url.split("#", maxsplit=1)[0]
        target_execution_url = f"{current_base_url}#/main/workspace/workflows/{workflow_context.workflow_uuid}/execution"

        with allure.step("Open workflow execution page"):
            if not workflow_page.is_ready_for_execution(workflow_context.workflow_uuid):
                authenticated_page.goto(target_execution_url, wait_until="domcontentloaded")
                workflow_page.wait_for_workflow_page(workflow_context.workflow_uuid)

        return workflow_page

    def _execute_with_request_context(
        self,
        workflow_page: WorkflowPage,
        context_case: ContextMappingCase,
        *,
        require_output: bool = True,
    ) -> str:
        with allure.step(f"Execute workflow with request context for {context_case.case_id}"):
            workflow_page.click_execution_tab()
            workflow_page.fill_prompt(context_case.prompt)
            workflow_page.set_request_context_entries(context_case.request_context)
            workflow_page.click_run_workflow()
            workflow_page.check_workflow_response()
            actual_output = workflow_page.extract_workflow_output_text()
            if require_output:
                assert actual_output.strip(), "Workflow output should not be empty"
            return actual_output

    @allure.feature("Execution Context Mapping")
    @allure.story("Inject request context into MCP execution context and verify it in trace")
    def test_execution_context_injection_into_mcp_tool_c5185(
        self,
        context_mapping_class_setup: ContextMappingWorkflowContext,
        authenticated_page: Page,
    ) -> None:
        """Verify request context is injected into _agent_context.execution_context in execution trace."""
        workflow_page = self._open_execution_page(context_mapping_class_setup, authenticated_page)
        actual_output = self._execute_with_request_context(workflow_page, CONTEXT_MAPPING_INJECTION_CASE)

        with allure.step("Open agent node trace and expand details"):
            workflow_page.click_workflow_node_by_id(context_mapping_class_setup.agent_instance_id)
            workflow_page.expand_trace_modal()
            trace_payload_text = workflow_page.extract_trace_modal_payload()

        with allure.step("Assert execution context was injected into trace"):
            trace_payload = json.loads(trace_payload_text)
            expected_email = CONTEXT_MAPPING_INJECTION_CASE.request_context["email_id"]

            assert trace_payload["initial_state"]["_agent_context"]["execution_context"]["email_id"] == expected_email, (
                "Initial state execution_context email_id mismatch"
            )
            assert trace_payload["result"]["_agent_context"]["execution_context"]["email_id"] == expected_email, (
                "Result execution_context email_id mismatch"
            )
            assert trace_payload["result"]["request_context"]["email_id"] == expected_email, "Request context email_id mismatch"
            assert actual_output.strip(), "Workflow output should not be empty"
            assert '"execution_context": {\n        "email_id": "john.doe@scb.co.th"' in trace_payload_text, (
                "Trace payload does not contain the expected execution_context fragment"
            )

    @allure.feature("RBAC Context Mapping")
    @allure.story("Filter employee directory results for EMPLOYEE role using injected execution context")
    def test_rbac_filtering_for_employee_role_c5186(
        self,
        context_mapping_class_setup: ContextMappingWorkflowContext,
        authenticated_page: Page,
    ) -> None:
        """Verify EMPLOYEE request context values are present in execution trace."""
        workflow_page = self._open_execution_page(context_mapping_class_setup, authenticated_page)
        self._execute_with_request_context(
            workflow_page,
            CONTEXT_MAPPING_RBAC_EMPLOYEE_CASE,
            require_output=False,
        )

        with allure.step("Open agent node trace and expand details"):
            workflow_page.click_workflow_node_by_id(context_mapping_class_setup.agent_instance_id)
            workflow_page.expand_trace_modal()
            trace_payload_text = workflow_page.extract_trace_modal_payload()

        with allure.step("Assert EMPLOYEE execution context values in trace"):
            trace_payload = json.loads(trace_payload_text)
            expected_email = CONTEXT_MAPPING_RBAC_EMPLOYEE_CASE.request_context["email_id"]
            expected_role = CONTEXT_MAPPING_RBAC_EMPLOYEE_CASE.request_context["role"]

            assert expected_email in trace_payload_text, "Trace does not contain the expected email_id"
            assert expected_role in trace_payload_text, "Trace does not contain the expected role"

            execution_context = (
                trace_payload.get("initial_state", {})
                .get("_agent_context", {})
                .get(
                    "execution_context",
                    {},
                )
            )
            assert execution_context.get("email_id") == expected_email, "Initial execution_context email_id mismatch"
            assert execution_context.get("role") == expected_role, "Initial execution_context role mismatch"
            result_execution_context = (
                trace_payload.get("result", {})
                .get("_agent_context", {})
                .get(
                    "execution_context",
                    {},
                )
            )
            assert result_execution_context.get("email_id") == expected_email, "Result execution_context email_id mismatch"
            assert result_execution_context.get("role") == expected_role, "Result execution_context role mismatch"
