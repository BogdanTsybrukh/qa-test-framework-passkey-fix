"""
Attestation tests for OpenAI agentic workflows.
"""

import json
from collections.abc import Generator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.attestation_page import AttestationPage
from qa_test_framework.services.agentic_ai_workflow_service import (
    AgenticAIWorkflowService,
)
from tests.agentic.dataprovider.ai_provider_config import AIProviderRegistry


@dataclass
class AttestationTestContext:
    """Shared resources for attestation tests."""

    service: AgenticAIWorkflowService
    workspace_uuid: str
    workspace_data: dict[str, Any]
    report_dir: Path
    workflow_ids: list[str]


@dataclass(frozen=True)
class WorkflowSession:
    """Structured workflow metadata."""

    workflow_uuid: str
    workflow_name: str


@dataclass(frozen=True)
class LaunchedWorkflow:
    """Launched workflow state for reusable tests."""

    workflow_uuid: str
    service: AgenticAIWorkflowService
    report_dir: Path


class AttestationWorkflowManager:
    """Lifecycle operations for OpenAI attestation workflows."""

    def __init__(
        self,
        *,
        service: AgenticAIWorkflowService,
        workspace_uuid: str,
        workflow_ids: list[str],
    ) -> None:
        self.service = service
        self.workspace_uuid = workspace_uuid
        self.workflow_ids = workflow_ids

    def create_openai_workflow(self, *, api_key: str) -> WorkflowSession:
        with allure.step("Create OpenAI workflow container"):
            workflow_data = self.service.create_workflow(self.workspace_uuid)
            workflow_uuid = workflow_data["uuid"]
            workflow_name = workflow_data.get("name", f"workflow-{workflow_uuid[:8]}")
            self.workflow_ids.append(workflow_uuid)

            allure.attach(
                json.dumps(workflow_data, indent=2),
                name="created_workflow",
                attachment_type=allure.attachment_type.JSON,
            )

        with allure.step("Patch workflow with OpenAI node configuration"):
            patch_payload = self.service.build_openai_patch_payload(api_key=api_key)
            patch_response = self.service.patch_workflow(workflow_uuid, patch_payload)
            assert "workflowGraph" in patch_response

        with allure.step("Request workflow review and launch"):
            workflow_state = self.service.get_workflow(workflow_uuid)
            workflow_graph = workflow_state.get("workflowGraph")
            assert workflow_graph

            review_response = self.service.request_review(workflow_uuid, workflow_graph=workflow_graph)
            assert review_response.get("status") in {"accepted", "pending"}
            self.service.wait_for_status(workflow_uuid, expected_statuses={"accepted", "launching"})

            launch_response = self.service.launch_workflow(workflow_uuid)
            assert launch_response.get("status") in {"accepted", "launching"}
            live_state = self.service.wait_for_status(workflow_uuid, expected_statuses={"live"})

            allure.attach(
                json.dumps(live_state, indent=2),
                name="workflow_live_state",
                attachment_type=allure.attachment_type.JSON,
            )

        return WorkflowSession(workflow_uuid=workflow_uuid, workflow_name=workflow_name)


def _load_openai_api_key() -> str:
    try:
        provider = AIProviderRegistry.get_provider("openai")
    except (KeyError, ValueError) as exc:
        pytest.skip(f"OpenAI provider configuration missing: {exc}")
    else:
        return provider.api_key


@pytest.fixture(scope="class")
def agentic_attestation_class_setup(
    agentic_auth_tokens: dict[str, str],
    tmp_path_factory: pytest.TempPathFactory,
) -> Generator[AttestationTestContext]:
    """Provision shared resources for agentic attestation workflow tests."""
    service = None
    workspace_uuid = None
    context: AttestationTestContext | None = None

    try:
        tokens = agentic_auth_tokens
        service = AgenticAIWorkflowService(tokens=tokens)
        workspace_data = service.create_workspace()
        workspace_uuid = workspace_data["uuid"]

        report_dir = tmp_path_factory.mktemp("attestation_reports")

        context = AttestationTestContext(
            service=service,
            workspace_uuid=workspace_uuid,
            workspace_data=workspace_data,
            report_dir=report_dir,
            workflow_ids=[],
        )

        allure.attach(
            json.dumps(workspace_data, indent=2),
            name="attestation_workspace",
            attachment_type=allure.attachment_type.JSON,
        )

        yield context

    finally:
        if service:
            workflow_ids = context.workflow_ids if context else []
            for workflow_uuid in workflow_ids:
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


@pytest.fixture(scope="class")
def launched_openai_workflow(agentic_attestation_class_setup: AttestationTestContext) -> LaunchedWorkflow:
    """Create and launch a single OpenAI workflow for all attestation tests to use."""
    api_key = _load_openai_api_key()
    manager = AttestationWorkflowManager(
        service=agentic_attestation_class_setup.service,
        workspace_uuid=agentic_attestation_class_setup.workspace_uuid,
        workflow_ids=agentic_attestation_class_setup.workflow_ids,
    )
    session = manager.create_openai_workflow(api_key=api_key)

    return LaunchedWorkflow(
        workflow_uuid=session.workflow_uuid,
        service=agentic_attestation_class_setup.service,
        report_dir=agentic_attestation_class_setup.report_dir,
    )


@pytest.mark.agentic_workflow
@pytest.mark.opaque_sdk
@pytest.mark.regression
@allure.epic("Agentic Workflows - Attestation")
class TestAttestationServices:
    """Tests for attestation functionality in OpenAI agentic workflows."""

    @allure.feature("Attestation")
    @allure.story("OpenAI Agent Attestation Comprehensive")
    @pytest.mark.sanity
    @pytest.mark.parametrize(
        ("request_report", "expected_has_attestation", "description"),
        [
            (True, True, "request_report=True should enable attestation"),
            (False, False, "request_report=False should disable attestation"),
            (1, True, "request_report=1 should enable attestation"),
            (0, False, "request_report=0 should disable attestation"),
        ],
    )
    def test_attestation_parameter_variations(
        self,
        launched_openai_workflow: LaunchedWorkflow,
        *,
        request_report: bool | int,
        expected_has_attestation: bool,
        description: str,
    ) -> None:
        """Test attestation with various request_report parameter values."""
        workflow_uuid = launched_openai_workflow.workflow_uuid
        service = launched_openai_workflow.service
        report_dir = launched_openai_workflow.report_dir

        with allure.step(f"Testing {description}"):
            response = service.invoke_workflow(
                workflow_uuid=workflow_uuid,
                prompt="Hello",
                request_report=bool(request_report),
                report_path=str(report_dir) if expected_has_attestation else None,
                appraisal_path=str(report_dir) if expected_has_attestation else None,
            )

            allure.attach(
                f"Request report: {request_report}\nDescription: {description}\nResponse: {response}",
                name=f"request_report_{request_report}_test",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Validate basic response
            assert "response" in response, "Response should contain 'response' field"
            agent_response = response["response"]
            assert agent_response, "Agent should provide a response"
            assert len(agent_response) > 5, "Agent response should be substantial"

            # Validate attestation presence
            has_attestation = "__appraisal__" in response
            assert has_attestation == expected_has_attestation, (
                f"Expected attestation={expected_has_attestation}, got {has_attestation} for {description}"
            )

            if expected_has_attestation:
                appraisal = response["__appraisal__"]
                assert appraisal.ok, "Attestation appraisal should be successful"

            # Validate response content
            assert "hello" in agent_response.lower(), f"Response should acknowledge 'Hello'. Got: {agent_response}"

            allure.attach(
                f"Agent response: {agent_response}\nAttestation: {has_attestation}",
                name=f"result_{request_report}",
                attachment_type=allure.attachment_type.TEXT,
            )

            print(f"[INFO] ✅ {description} - passed")

    @allure.feature("Attestation")
    @allure.story("Attestation Report File Generation")
    @pytest.mark.sanity
    def test_attestation_report_file_generation(self, launched_openai_workflow: LaunchedWorkflow) -> None:
        """Test that attestation reports are generated and stored as files."""
        workflow_uuid = launched_openai_workflow.workflow_uuid
        service = launched_openai_workflow.service
        report_dir = launched_openai_workflow.report_dir

        with allure.step("Invoke workflow with attestation to generate report files"):
            # Ensure report_dir exists
            report_dir.mkdir(parents=True, exist_ok=True)

            # Get initial file count in report_dir
            initial_files = set(report_dir.iterdir())

            response = service.invoke_workflow(
                workflow_uuid=workflow_uuid,
                prompt="Generate a short poem about privacy.",
                request_report=True,
                report_path=str(report_dir),
                appraisal_path=str(report_dir),
            )

            # Validate response has appraisal
            assert "__appraisal__" in response, "Response should contain attestation appraisal"
            appraisal = response["__appraisal__"]
            assert appraisal.ok, "Attestation appraisal should be successful"

        with allure.step("Validate report files were generated"):
            # Check for new files in report_dir
            final_files = set(report_dir.iterdir())
            new_files = final_files - initial_files

            assert len(new_files) >= 2, f"Expected at least 2 new files (report and appraisal log), found {len(new_files)}"

            report_file_found = False
            appraisal_file_found = False

            for f_name in new_files:
                file_path = report_dir / f_name
                if "report" in f_name.name and f_name.name.endswith(".jwt"):
                    report_file_found = True
                    allure.attach.file(file_path, name=f"Generated Report: {f_name}", attachment_type=allure.attachment_type.TEXT)
                elif f_name.name.endswith(".log"):
                    appraisal_file_found = True
                    allure.attach.file(
                        file_path,
                        name=f"Generated Appraisal Log: {f_name}",
                        attachment_type=allure.attachment_type.TEXT,
                    )

            # Log all new files for debugging
            allure.attach(
                f"New files in report_dir: {list(new_files)}",
                name="new_files_in_report_dir",
                attachment_type=allure.attachment_type.TEXT,
            )

            assert report_file_found, f"Attestation report file (.jwt) was not found. New files: {list(new_files)}"
            assert appraisal_file_found, f"Attestation appraisal log file (.log) was not found. New files: {list(new_files)}"

            print(f"[INFO] ✅ Attestation report and appraisal log files generated successfully in {report_dir}")

    @allure.feature("Attestation")
    @allure.story("Attestation Edge Cases")
    @pytest.mark.parametrize(
        ("request_val", "expect_attestation", "should_raise", "description"),
        [
            (True, True, False, "Boolean True"),
            (False, False, False, "Boolean False"),
            (1, True, False, "Integer 1"),
            (0, False, False, "Integer 0"),
            ("true", True, False, "String 'true' (truthy)"),
            ("false", True, False, "String 'false' (truthy)"),
            ("TRUE", True, False, "String 'TRUE' (truthy)"),
            ("FALSE", True, False, "String 'FALSE' (truthy)"),
        ],
    )
    def test_attestation_edge_cases(
        self,
        launched_openai_workflow: LaunchedWorkflow,
        *,
        request_val: bool | int | str,
        expect_attestation: bool,
        should_raise: bool,
        description: str,
    ) -> None:
        """Test attestation with edge case parameter values."""
        workflow_uuid = launched_openai_workflow.workflow_uuid
        service = launched_openai_workflow.service
        report_dir = launched_openai_workflow.report_dir

        with allure.step(f"Test {description} (should raise: {should_raise})"):
            try:
                # Convert request_val to bool: bool/int/str use bool() (strings are truthy if non-empty)
                request_report_bool = bool(request_val) if isinstance(request_val, (bool, int, str)) else False

                response = service.invoke_workflow(
                    workflow_uuid=workflow_uuid,
                    prompt="Test edge case",
                    request_report=request_report_bool,
                    report_path=str(report_dir) if expect_attestation else None,
                    appraisal_path=str(report_dir) if expect_attestation else None,
                )

                if should_raise:
                    allure.attach(
                        f"❌ Expected exception for {description}, but got response: {response}",
                        name=f"edge_case_{request_val}_unexpected_success",
                        attachment_type=allure.attachment_type.TEXT,
                    )
                    print(f"[WARNING] Edge case {description} did not raise exception as expected")
                    pytest.fail(f"Expected exception for {description}, but got response")
                else:
                    has_attestation = "__appraisal__" in response

                    assert has_attestation == expect_attestation, (
                        f"Attestation mismatch for {description}: expected {expect_attestation}, got {has_attestation}"
                    )

                    if expect_attestation:
                        appraisal = response["__appraisal__"]
                        assert appraisal.ok, "Attestation appraisal should be successful"

                    allure.attach(
                        f"✅ {description} passed with attestation={has_attestation}",
                        name=f"edge_case_{request_val}_result",
                        attachment_type=allure.attachment_type.TEXT,
                    )
                    print(f"[INFO] ✅ {description} - passed")

            except Exception as exc:
                if not should_raise:
                    allure.attach(
                        f"❌ Unexpected exception for {description}: {type(exc).__name__}: {exc}",
                        name=f"edge_case_{request_val}_unexpected_error",
                        attachment_type=allure.attachment_type.TEXT,
                    )
                    raise
                allure.attach(
                    f"✅ Expected exception for {description}: {type(exc).__name__}: {exc}",
                    name=f"edge_case_{request_val}_expected_error",
                    attachment_type=allure.attachment_type.TEXT,
                )
                print(f"[INFO] ✅ {description} correctly raised exception: {type(exc).__name__}")

    @allure.feature("Attestation")
    @allure.story("Drill into Individual Node Attestation Report - UI Verification")
    @pytest.mark.sanity
    @pytest.mark.ui
    def test_attestation_ui_verification(
        self,
        agentic_attestation_class_setup: AttestationTestContext,
        authenticated_page: Page,
    ) -> None:
        """Test UI verification of attestation report after workflow execution.

        This test:
        1. Creates and launches a workflow with attestation
        2. Invokes the workflow to generate attestation
        3. Navigates to Trust > Attestation in UI
        4. Finds the node in the table
        5. Clicks Result link to open attestation modal
        6. Verifies all attestation details in the modal
        7. Checks for OTCB vs AKS deployment differences
        """
        service = agentic_attestation_class_setup.service
        workflow_ids = agentic_attestation_class_setup.workflow_ids
        report_dir = agentic_attestation_class_setup.report_dir
        manager = AttestationWorkflowManager(
            service=service,
            workspace_uuid=agentic_attestation_class_setup.workspace_uuid,
            workflow_ids=workflow_ids,
        )

        workflow_uuid = None
        workflow_name = None

        try:
            # Step 1: Create workflow with attestation
            with allure.step("Load OpenAI provider configuration"):
                api_key = _load_openai_api_key()

            session = manager.create_openai_workflow(api_key=api_key)
            workflow_uuid = session.workflow_uuid
            workflow_name = session.workflow_name

            # Step 2: Invoke workflow with attestation
            with allure.step("Invoke workflow with attestation to generate report"):
                report_dir.mkdir(parents=True, exist_ok=True)

                response = service.invoke_workflow(
                    workflow_uuid=workflow_uuid,
                    prompt="Generate a test response for attestation UI verification.",
                    request_report=True,
                    report_path=str(report_dir),
                    appraisal_path=str(report_dir),
                )

                # Validate attestation was generated
                assert "__appraisal__" in response, "Response should contain attestation appraisal"
                appraisal = response["__appraisal__"]
                assert appraisal.ok, "Attestation appraisal should be successful"

                allure.attach(
                    f"Workflow: {workflow_name}\nWorkflow UUID: {workflow_uuid}\nAttestation: OK",
                    name="attestation_generated",
                    attachment_type=allure.attachment_type.TEXT,
                )

            # Step 3: UI Verification - Navigate to Trust > Attestation
            with allure.step("Navigate to Trust > Attestation page"):
                attestation_page = AttestationPage(authenticated_page)
                attestation_page.navigate_to_attestation()

            # Step 4: Reset UI state
            with allure.step("Reset UI state to default"):
                attestation_page.reset_ui_state()

            # Step 5: Find node in table and click Result link
            with allure.step("Find node row in attestation table and click Result link"):
                # Wait a bit for the attestation to appear in the UI
                # The attestation may take some time to appear in the table
                authenticated_page.wait_for_timeout(5000)

                # Try to find the node row by workflow name
                # If that doesn't work, we'll try to find any row with a Result link
                try:
                    node_row = attestation_page.find_node_row_by_workflow(workflow_name, timeout=60000)
                except Exception:
                    node_row = attestation_page.find_any_row_with_result_link(max_rows=20, timeout=60000)

                attestation_page.click_result_link(node_row)

            # Step 6: Verify modal is open
            with allure.step("Verify attestation results modal is open"):
                attestation_page.verify_modal_open()

            # Step 7: Verify general attestation information
            with allure.step("Verify general attestation information"):
                attestation_page.verify_attestation_info(workflow_name=workflow_name)

            # Step 8: Determine deployment type and verify accordingly
            with allure.step("Determine deployment type (OTCB vs AKS)"):
                is_otcb = attestation_page.determine_deployment_type()
                allure.attach(
                    f"Deployment type: {'OTCB' if is_otcb else 'AKS'}",
                    name="deployment_type",
                    attachment_type=allure.attachment_type.TEXT,
                )

            # Step 9: Verify Root of Trust section
            with allure.step("Verify Root of Trust section"):
                attestation_page.verify_root_of_trust(is_otcb=is_otcb)

            # Step 10: Verify Platform attestation checks
            with allure.step("Verify Platform attestation checks"):
                attestation_page.verify_platform_attestation_checks(is_otcb=is_otcb)

            # Step 11: Verify Microsoft Azure Attestation Service section
            with allure.step("Verify Microsoft Azure Attestation Service section"):
                attestation_page.verify_azure_attestation_service()

            # Step 12: Verify Measurement evidence section
            with allure.step("Verify Measurement evidence section"):
                attestation_page.verify_measurement_evidence(is_otcb=is_otcb)

            # Step 13: Verify Download report button
            with allure.step("Verify Download report button is present"):
                attestation_page.verify_download_report_button()

            # Step 14: Close modal
            with allure.step("Close attestation results modal"):
                attestation_page.close_modal()

            # Take screenshot for documentation
            with allure.step("Capture final state screenshot"):
                screenshot = authenticated_page.screenshot(full_page=True)
                allure.attach(
                    screenshot,
                    name="Attestation UI Verification Complete",
                    attachment_type=allure.attachment_type.PNG,
                )

            print(f"[INFO] ✅ Attestation UI verification completed successfully for workflow: {workflow_name}")

        except Exception:
            # Attach screenshot on failure
            try:
                screenshot = authenticated_page.screenshot(full_page=True)
                allure.attach(
                    screenshot,
                    name="Attestation UI Verification Failure",
                    attachment_type=allure.attachment_type.PNG,
                )
            except Exception:
                pass
            raise
