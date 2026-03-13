"""SCBX workflow tests with shared class-level setup, UI execution, and DeepEval validation."""

from __future__ import annotations

import json
import time
from collections.abc import Generator
from dataclasses import dataclass
from typing import Any, cast

import allure
import pytest
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from playwright.sync_api import Page

from qa_test_framework.pages.workflow_page import WorkflowPage
from qa_test_framework.services.agentic_ai_workflow_service import (
    AgenticAIWorkflowService,
)
from tests.agentic.dataprovider.scbx_flow_data import (
    MAX_VALIDATION_ATTEMPTS,
    SCBX_PROMPT_CASES,
    WORKFLOW_NAME_PREFIX,
    WORKSPACE_NAME_PREFIX,
    ScbxPromptCase,
    build_scbx_workflow_payload,
    resolve_azure_ai_retriever_api_key,
    resolve_azure_llm_service_api_key,
    resolve_deepeval_model,
    resolve_postgres_db_password,
)

SCBX_SANITY_PROMPT_CASES = [case for case in SCBX_PROMPT_CASES if case.case_id == "C5190"]
SCBX_FULL_REGRESSION_PROMPT_CASES = [case for case in SCBX_PROMPT_CASES if case.case_id != "C5190"]


@dataclass(frozen=True)
class ScbxWorkflowContext:
    """Shared SCBX workflow metadata for test methods."""

    service: AgenticAIWorkflowService
    workspace_uuid: str
    workspace_name: str
    workflow_uuid: str
    workflow_name: str


@dataclass(frozen=True)
class DeepEvalResult:
    """Simple normalized DeepEval result payload."""

    score: float
    passed: bool
    reason: str | None


class ScbxDeepEvalValidator:
    """Light adapter around DeepEval to validate SCBX prompt responses."""

    @classmethod
    def evaluate(cls, prompt_case: ScbxPromptCase, actual_output: str) -> DeepEvalResult:
        judge_model = resolve_deepeval_model()

        metric = GEval(
            name="SCBX Correctness",
            criteria=prompt_case.judge_criteria,
            evaluation_steps=list(prompt_case.judge_steps),
            evaluation_params=[
                LLMTestCaseParams.INPUT,
                LLMTestCaseParams.EXPECTED_OUTPUT,
                LLMTestCaseParams.ACTUAL_OUTPUT,
            ],
            threshold=prompt_case.judge_threshold,
            model=judge_model,
            async_mode=False,
        )

        test_case = LLMTestCase(
            input=prompt_case.prompt,
            expected_output=prompt_case.expected_output,
            actual_output=actual_output,
        )
        metric.measure(test_case)

        score = float(getattr(metric, "score", 0.0) or 0.0)
        success_attr = getattr(metric, "success", None)
        passed = bool(success_attr) if success_attr is not None else score >= prompt_case.judge_threshold
        reason = cast("str | None", getattr(metric, "reason", None))

        return DeepEvalResult(
            score=score,
            passed=passed,
            reason=reason,
        )


def _is_acceptable_execution_error(prompt_case: ScbxPromptCase, error: Exception) -> bool:
    """Return True when a blocked workflow execution is acceptable for the prompt case."""
    error_text = f"{type(error).__name__}: {error}".lower()
    return any(fragment.lower() in error_text for fragment in prompt_case.acceptable_execution_errors)


@pytest.fixture(scope="class")
def scbx_flow_class_setup(
    authenticated_session: dict[str, Any],
) -> Generator[ScbxWorkflowContext]:
    """Create one SCBX workspace+workflow for the whole class, then clean up once."""

    service: AgenticAIWorkflowService | None = None
    workspace_uuid: str | None = None
    workflow_uuid: str | None = None

    try:
        context = authenticated_session["context"]
        cookies = context.cookies()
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

        with allure.step("Create SCBX workspace"):
            workspace_data = service.create_workspace(workspace_name=workspace_name)
            workspace_uuid = workspace_data["uuid"]

        with allure.step("Create SCBX workflow container"):
            workflow_data = service.create_workflow(
                workspace_uuid=workspace_uuid,
                workflow_name=workflow_name,
            )
            workflow_uuid = workflow_data["uuid"]

        with allure.step("Patch workflow with SCBX graph and tool configuration"):
            llm_service_api_key = resolve_azure_llm_service_api_key()
            azure_ai_retriever_api_key = resolve_azure_ai_retriever_api_key()
            postgres_db_password = resolve_postgres_db_password()
            workflow_payload = build_scbx_workflow_payload(
                llm_service_api_key=llm_service_api_key,
                azure_ai_retriever_api_key=azure_ai_retriever_api_key,
                postgres_db_password=postgres_db_password,
            )
            patch_response = service.patch_workflow(workflow_uuid, workflow_payload)
            assert "workflowGraph" in patch_response, "SCBX workflow patch failed to return workflowGraph"

        with allure.step("Request review and launch SCBX workflow"):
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
                name="scbx_workflow_live_state",
                attachment_type=allure.attachment_type.JSON,
            )

        with allure.step("Workflow smoke check through SDK invocation"):
            smoke_prompt = "Say READY in one short sentence."
            try:
                smoke_response = service.invoke_workflow(
                    workflow_uuid=workflow_uuid,
                    prompt=smoke_prompt,
                    max_wait_seconds=120,
                    retry_interval_seconds=2.0,
                )
                assert smoke_response.get("response"), "SCBX workflow smoke response is empty"
            except Exception as smoke_error:
                allure.attach(
                    f"Smoke check failed but setup will continue for debugging: {type(smoke_error).__name__}: {smoke_error}",
                    name="scbx_smoke_check_warning",
                    attachment_type=allure.attachment_type.TEXT,
                )

        context = ScbxWorkflowContext(
            service=service,
            workspace_uuid=workspace_uuid,
            workspace_name=workspace_name,
            workflow_uuid=workflow_uuid,
            workflow_name=workflow_name,
        )

        allure.attach(
            json.dumps(
                {
                    "workspace_uuid": workspace_uuid,
                    "workspace_name": workspace_name,
                    "workflow_uuid": workflow_uuid,
                    "workflow_name": workflow_name,
                },
                indent=2,
            ),
            name="scbx_shared_context",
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
                    name=f"scbx_workflow_stop_warning_{workflow_uuid}",
                    attachment_type=allure.attachment_type.TEXT,
                )

            try:
                service.cancel_review(workflow_uuid)
            except Exception as cancel_error:  # pragma: no cover - cleanup best effort
                allure.attach(
                    str(cancel_error),
                    name=f"scbx_workflow_cancel_review_warning_{workflow_uuid}",
                    attachment_type=allure.attachment_type.TEXT,
                )

            try:
                service.delete_workflow(workflow_uuid)
            except Exception as workflow_delete_error:  # pragma: no cover - cleanup best effort
                allure.attach(
                    str(workflow_delete_error),
                    name=f"scbx_workflow_delete_warning_{workflow_uuid}",
                    attachment_type=allure.attachment_type.TEXT,
                )

        if service and workspace_uuid:
            try:
                service.archive_workspace(workspace_uuid)
            except Exception as workspace_archive_error:  # pragma: no cover - cleanup best effort
                allure.attach(
                    str(workspace_archive_error),
                    name=f"scbx_workspace_archive_warning_{workspace_uuid}",
                    attachment_type=allure.attachment_type.TEXT,
                )


@pytest.mark.agentic_workflow
@pytest.mark.opaque_sdk
@pytest.mark.ui
@pytest.mark.regression
@allure.epic("Agentic Workflows - SCBX")
class TestScbxFlow:
    """SCBX workflow execution and response quality checks."""

    def _execute_prompt_case(
        self,
        scbx_flow_class_setup: ScbxWorkflowContext,
        authenticated_page: Page,
        prompt_case: ScbxPromptCase,
    ) -> None:
        """Execute SCBX workflow from UI and evaluate response correctness with up to 3 attempts."""

        workflow_page = WorkflowPage(authenticated_page)
        current_base_url = authenticated_page.url.split("#", maxsplit=1)[0]
        target_execution_url = f"{current_base_url}#/main/workspace/workflows/{scbx_flow_class_setup.workflow_uuid}/execution"

        with allure.step("Open shared SCBX workflow in UI if needed"):
            if workflow_page.is_ready_for_execution(scbx_flow_class_setup.workflow_uuid):
                allure.attach(
                    f"Reusing current workflow execution page: {authenticated_page.url}",
                    name="SCBX Workflow Reuse",
                    attachment_type=allure.attachment_type.TEXT,
                )
            else:
                authenticated_page.goto(target_execution_url, wait_until="domcontentloaded")
                workflow_page.wait_for_workflow_page(scbx_flow_class_setup.workflow_uuid)

        attempt_failures: list[dict[str, Any]] = []

        for attempt in range(1, MAX_VALIDATION_ATTEMPTS + 1):
            with allure.step(f"Execute prompt case {prompt_case.case_id} - attempt {attempt}/{MAX_VALIDATION_ATTEMPTS}"):
                try:
                    workflow_page.click_execution_tab()
                    workflow_page.fill_prompt(prompt_case.prompt)
                    workflow_page.click_run_workflow()
                    workflow_page.check_workflow_response()
                    actual_output = workflow_page.extract_workflow_output_text()

                    judge_result = ScbxDeepEvalValidator.evaluate(prompt_case, actual_output)

                    allure.attach(
                        json.dumps(
                            {
                                "case_id": prompt_case.case_id,
                                "attempt": attempt,
                                "score": judge_result.score,
                                "passed": judge_result.passed,
                                "reason": judge_result.reason,
                                "expected_output": prompt_case.expected_output,
                                "actual_output": actual_output,
                            },
                            indent=2,
                            ensure_ascii=False,
                        ),
                        name=f"scbx_deepeval_attempt_{attempt}",
                        attachment_type=allure.attachment_type.JSON,
                    )

                    if judge_result.passed:
                        return

                    attempt_failures.append(
                        {
                            "attempt": attempt,
                            "score": judge_result.score,
                            "reason": judge_result.reason,
                            "actual_output": actual_output,
                        },
                    )
                except Exception as exc:
                    if _is_acceptable_execution_error(prompt_case, exc):
                        allure.attach(
                            json.dumps(
                                {
                                    "case_id": prompt_case.case_id,
                                    "attempt": attempt,
                                    "accepted_blocked_execution": True,
                                    "reason": f"{type(exc).__name__}: {exc}",
                                },
                                indent=2,
                                ensure_ascii=False,
                            ),
                            name=f"scbx_accepted_execution_error_attempt_{attempt}",
                            attachment_type=allure.attachment_type.JSON,
                        )
                        return

                    attempt_failures.append(
                        {
                            "attempt": attempt,
                            "error": f"{type(exc).__name__}: {exc}",
                        },
                    )

                    if attempt < MAX_VALIDATION_ATTEMPTS:
                        authenticated_page.wait_for_timeout(15)
                        continue
                    raise

        allure.attach(
            json.dumps(attempt_failures, indent=2, ensure_ascii=False),
            name="scbx_attempt_failures",
            attachment_type=allure.attachment_type.JSON,
        )
        pytest.fail(
            f"Prompt case {prompt_case.case_id} failed DeepEval validation after {MAX_VALIDATION_ATTEMPTS} attempts",
        )

    @allure.feature("SCBX UI Execution")
    @allure.story("Run SCBX workflow from UI and validate sanity response with DeepEval")
    @pytest.mark.sanity
    @pytest.mark.parametrize(
        "prompt_case",
        SCBX_SANITY_PROMPT_CASES,
        ids=[case.case_id for case in SCBX_SANITY_PROMPT_CASES],
    )
    def test_scbx_ui_execution_sanity(
        self,
        scbx_flow_class_setup: ScbxWorkflowContext,
        authenticated_page: Page,
        prompt_case: ScbxPromptCase,
    ) -> None:
        """Execute the SCBX sanity workflow case from UI and validate it with DeepEval."""
        self._execute_prompt_case(scbx_flow_class_setup, authenticated_page, prompt_case)

    @allure.feature("SCBX UI Execution")
    @allure.story("Run SCBX workflow from UI and validate regression responses with DeepEval")
    @pytest.mark.parametrize(
        "prompt_case",
        SCBX_FULL_REGRESSION_PROMPT_CASES,
        ids=[case.case_id for case in SCBX_FULL_REGRESSION_PROMPT_CASES],
    )
    def test_scbx_ui_execution_fullregression(
        self,
        scbx_flow_class_setup: ScbxWorkflowContext,
        authenticated_page: Page,
        prompt_case: ScbxPromptCase,
    ) -> None:
        """Execute the SCBX full-regression workflow cases from UI and validate them with DeepEval."""
        self._execute_prompt_case(scbx_flow_class_setup, authenticated_page, prompt_case)
