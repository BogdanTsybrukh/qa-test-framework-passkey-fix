"""E2E test for workflow creation with Azure AI Search and OpenAI integrations."""

from typing import Any

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.integrations_page import IntegrationsPage
from qa_test_framework.pages.workflow_page import WorkflowPage
from qa_test_framework.pages.workflows_page import WorkflowsPage
from qa_test_framework.services.agentic_ai_workflow_service import (
    AgenticAIWorkflowService,
)
from qa_test_framework.utils.config import Config
from tests.utils.test_helpers import generate_unique_suffix


@allure.epic("Workflow Management")
@allure.feature("Workflow Creation E2E")
@pytest.mark.regression
class TestWorkflowCreationE2E:
    """E2E test cases for workflow creation with integrations."""

    @allure.story("Create Workflow with Azure AI Search and OpenAI Integrations")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    @pytest.mark.ui
    def test_create_workflow_with_integrations_e2e(
        self,
        authenticated_page: Page,
        authenticated_session: dict[str, Any],
    ) -> None:
        """Test complete E2E flow for creating a workflow with integrations.

        This test covers:
        1. Create agentic workspace via API
        2. Create Azure AI Search Retriever integration via UI
        3. Share Azure AI Search integration with workspace
        4. Create OpenAI LLM integration via UI
        5. Share OpenAI integration with workspace
        6. Navigate to workspace via OpenAI integration drawer (click 3 dots, open drawer, click workspace link)
        7. Click Workflows tab
        8. Click workflow creation button (Create workflow or New workflow based on grid state)
        9. Fill in workflow name and description
        10. Click Save
        11. Configure workflow nodes:
            - Add LLM integration and connect to Start
            - Add Azure AI Search and connect to LLM
            - Add OpenAI Service agent and connect Azure AI -> OpenAI -> End
        12. Save the configured workflow

        Args:
            authenticated_page: Authenticated page fixture
            authenticated_session: Authenticated session with context for API calls
        """
        azure_api_key = Config.AZUREAI_API_KEY_DEMO
        if not azure_api_key or not azure_api_key.strip():
            pytest.skip("AZUREAI_API_KEY_DEMO not configured; skipping Azure workflow integration test.")
        azure_api_key = azure_api_key.strip()

        # Extract tokens from authenticated session
        context = authenticated_session["context"]
        cookies = context.cookies()

        tokens = {}
        for cookie in cookies:
            if cookie["name"] == "refreshTokenCookie":
                tokens["refreshTokenCookie"] = cookie["value"]
            elif cookie["name"] == "sessionTokenCookie":
                tokens["sessionTokenCookie"] = cookie["value"]
            elif cookie["name"] == "userIdentitySecret":
                tokens["userIdentitySecret"] = cookie["value"]

        # Initialize variables for cleanup
        workflow_service = None
        workspace_uuid = None
        workflow_uuid = None

        try:
            # Step 1: Create agentic workspace via API
            with allure.step("Create agentic workspace via API"):
                workflow_service = AgenticAIWorkflowService(tokens=tokens)
                workspace_data = workflow_service.create_workspace()
                workspace_name = workspace_data["name"]
                workspace_uuid = workspace_data["uuid"]

            allure.attach(
                f"Workspace Name: {workspace_name}\nWorkspace UUID: {workspace_uuid}",
                name="Workspace Data",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Generate unique suffix for integration names
            suffix = generate_unique_suffix()

            # Azure AI Search integration data (with unique suffix)
            azure_integration_name = f"RiskStream AzureAi {suffix}"
            azure_integration_description = ""  # Empty as per requirements
            azure_api_version = "2025-05-01-preview"
            azure_index_name = "audit-index"
            azure_search_service_name = "opaque-solutions-demo"

            # OpenAI integration data (with unique suffix)
            openai_integration_name = f"Business Name Extractor {suffix}"
            openai_integration_description = "Identifies and outputs the business name from a user query, formatted in quotes for consistent downstream processing."
            openai_api_key = Config.OPENAI_API_KEY
            openai_model = "gpt-4"  # Default
            openai_max_tokens = "4000"  # Using a reasonable default
            openai_prompt = "Rules: you are a query rewriter. output the business name, in the format business name with the whole thing in quotes"

            # Workflow data
            workflow_name = "RiskStream Workers Comp AI Assistant"
            workflow_description = "Insurance carriers use Opaque's secure chat to analyze audit data, assess risk, detect fraud, and ensure privacy compliance."

            # Attach test data to Allure
            allure.attach(
                f"Azure AI Search Integration:\n"
                f"  Name: {azure_integration_name}\n"
                f"  Description: {azure_integration_description}\n"
                f"  API Version: {azure_api_version}\n"
                f"  Index Name: {azure_index_name}\n"
                f"  Search Service: {azure_search_service_name}\n\n"
                f"OpenAI Integration:\n"
                f"  Name: {openai_integration_name}\n"
                f"  Description: {openai_integration_description}\n"
                f"  Model: {openai_model}\n"
                f"  Prompt: {openai_prompt}\n\n"
                f"Workflow:\n"
                f"  Name: {workflow_name}\n"
                f"  Description: {workflow_description}\n"
                f"  Workspace: {workspace_name}",
                name="Test Data",
                attachment_type=allure.attachment_type.TEXT,
            )

            integrations_page = IntegrationsPage(authenticated_page)

            # Step 2: Refresh page to sync UI
            with allure.step("Refresh page to sync UI"):
                authenticated_page.reload()

            # Step 2: Create Azure AI Search integration
            with allure.step("Create Azure AI Search Retriever integration"):
                integrations_page.create_azure_ai_search_integration_happy_path(
                    integration_name=azure_integration_name,
                    integration_description=azure_integration_description,
                    api_key=azure_api_key,
                    api_version=azure_api_version,
                    index_name=azure_index_name,
                    search_service_name=azure_search_service_name,
                )

            # Step 4: Share Azure AI Search integration with workspace
            # Note: share_integration_with_workspace will ensure we're on Integrations page
            with allure.step(f"Share Azure AI Search integration with workspace {workspace_name}"):
                integrations_page.share_integration_with_workspace(
                    integration_name=azure_integration_name,
                    workspace_name=workspace_name,
                )
            with allure.step("Refresh page to sync UI"):
                authenticated_page.reload()

            # Step 5: Create OpenAI integration
            with allure.step("Create OpenAI LLM integration"):
                integrations_page.create_openai_integration_happy_path(
                    integration_name=openai_integration_name,
                    integration_description=openai_integration_description,
                    api_key=openai_api_key,
                    model=openai_model,
                    max_tokens=openai_max_tokens,
                    prompt=openai_prompt,
                )

            # Step 6: Share OpenAI integration with workspace
            # Note: share_integration_with_workspace will ensure we're on Integrations page
            with allure.step(f"Share OpenAI integration with workspace {workspace_name}"):
                integrations_page.share_integration_with_workspace(
                    integration_name=openai_integration_name,
                    workspace_name=workspace_name,
                )

            # Step 7: Navigate to workspace via integration drawer
            with allure.step(f"Navigate to workspace '{workspace_name}' via OpenAI integration drawer"):
                integrations_page.navigate_to_workspace_shared(
                    integration_name=openai_integration_name,
                    workspace_name=workspace_name,
                )

            # Step 8: Click Workflows tab
            workflows_page = WorkflowsPage(authenticated_page)

            with allure.step("Click Workflows tab"):
                workflows_page.click_workflows_tab()

            # Step 9: Click workflow creation button (handles both "Create workflow" and "New workflow")
            with allure.step("Click workflow creation button"):
                workflows_page.click_workflow_creation_button()

            # Step 10: Fill in workflow name and description and save
            workflow_page = WorkflowPage(authenticated_page)

            with allure.step("Fill workflow details and save"):
                workflow_page.verify_workflow_page_loaded()
                workflow_page.create_workflow_happy_path(
                    workflow_name=workflow_name,
                    description=workflow_description,
                )

            # Step 11: Configure workflow nodes and connections
            # Strategy: Add and position ALL nodes first, then connect them
            # Target positions: Start(0,0) -> LLM(-200,-100) -> DataConnector(-10,100) -> OpenAI(160,-100) -> End(1240,0)

            # PHASE 1: Add and Position All Nodes
            with allure.step("PHASE 1: Add and position all nodes on canvas"):
                # 1. Add LLM node
                with allure.step("Expand LLMs accordion"):
                    workflow_page.expand_accordion("LLMs")

                with allure.step(f"Add LLM integration '{openai_integration_name}' to canvas"):
                    workflow_page.click_node_in_sidebar(node_name=openai_integration_name)

                with allure.step("Drag LLM node to position (-200, -100)"):
                    workflow_page.drag_node_on_canvas_to_position(
                        node_label=openai_integration_name,
                        target_x=-200,
                        target_y=-100,
                    )

                # 2. Add OpenAI Service node
                with allure.step("Expand Agents accordion"):
                    workflow_page.expand_accordion("Agents")

                with allure.step("Add OpenAI Service to canvas"):
                    workflow_page.click_node_in_sidebar(node_name="OpenAI Service")

                with allure.step("Drag OpenAI Service to position (160, -100)"):
                    workflow_page.drag_node_on_canvas_to_position(
                        node_label="OpenAI Service",
                        target_x=160,
                        target_y=-100,
                    )

                # 3. Add Data Connector node
                with allure.step("Expand Data connectors accordion"):
                    workflow_page.expand_accordion("Data connectors")

                with allure.step(f"Add Data connector '{azure_integration_name}' to canvas"):
                    workflow_page.click_node_in_sidebar(node_name=azure_integration_name)

                with allure.step("Drag Data connector to position (-10, 100)"):
                    workflow_page.drag_node_on_canvas_to_position(
                        node_label=azure_integration_name,
                        target_x=-10,
                        target_y=100,
                    )

            # PHASE 2: Connect All Nodes
            with allure.step("PHASE 2: Connect all nodes"):
                # Connection 1: Start -> LLM
                with allure.step("Connect Start node output to LLM prompt"):
                    workflow_page.connect_nodes(
                        source_node_label="Start",
                        source_handle="results",
                        target_node_label=openai_integration_name,
                        target_handle="prompt",
                    )

                # Connection 2: LLM -> Data Connector
                with allure.step("Connect LLM output to Data Connector query"):
                    workflow_page.connect_nodes(
                        source_node_label=openai_integration_name,
                        source_handle="response",
                        target_node_label=azure_integration_name,
                        target_handle="query",
                    )

                # Connection 3: Data Connector -> OpenAI Service
                with allure.step("Connect Data Connector results to OpenAI Service prompt"):
                    workflow_page.connect_nodes(
                        source_node_label=azure_integration_name,
                        source_handle="results",
                        target_node_label="OpenAI Service",
                        target_handle="prompt",
                    )

                # Connection 4: OpenAI Service -> End
                with allure.step("Connect OpenAI Service output to End node"):
                    workflow_page.connect_nodes(
                        source_node_label="OpenAI Service",
                        source_handle="response",
                        target_node_label="End",
                        target_handle="results",
                    )

            # Step 12: Configure OpenAI Service node settings
            context_prompt = """CONTEXT
You are a helpful AI agent answering questions about business data.
The appended JSON array contains the Azure AI Search results with information on the business unit.
The original user question is {state['prompt']}

RULES
1. Answer the user's question to the best of your ability with only the context from the JSON array.
2. Additionally, if the users question asks for a summary or information, find any fraud red flags. If there are any red flags, there will be negative connotation in the AUDITOR'S_COMMENTS field, such as, misrepresentations, inaccuracies, use of gift cards, or discrepancies. If the field says no discrepancies, there are not any discrepancies and these should not be included.
3. Note that the CARRIER_NAME is not the name of the business, but the name of the insurance carrier.
4. If there is no relevant data or no JSON array attached, output: No matching records."""

            with allure.step("Configure OpenAI Service node settings"):
                workflow_page.open_node_settings("OpenAI Service")
                workflow_page.fill_node_api_key(Config.OPENAI_API_KEY)
                workflow_page.fill_node_context_prompt(context_prompt)
                workflow_page.click_save_changes()

            # Step 13: Save workflow before requesting approval
            with allure.step("Save workflow and wait for loading to complete"):
                workflow_page.save_workflow_and_wait_for_loading()

            # Step 14: Launch workflow
            with allure.step("Launch workflow"):
                workflow_page.click_launch_workflow()

            with allure.step("Verify workflow status is Running"):
                workflow_page.verify_workflow_status("Running")

            # Step 15: Wait for workflow to be fully ready using SDK
            with allure.step("Wait for workflow to be fully ready (via SDK)"):
                workflow_url = authenticated_page.url
                # Extract workflow UUID for cleanup
                url_parts = workflow_url.split("/")
                try:
                    workflow_index = url_parts.index("workflow")
                    workflow_uuid = url_parts[workflow_index + 1]
                except ValueError:
                    workflow_uuid = url_parts[-2] if len(url_parts) >= 2 else url_parts[-1]

                workflow_service.wait_for_workflow_ready_from_url(
                    workflow_url=workflow_url,
                    status_timeout_seconds=120,
                    status_poll_interval=2.0,
                    readiness_max_wait_seconds=120,
                    readiness_retry_interval_seconds=2.0,
                )

            # Step 16: Execute workflow with test prompt
            with allure.step("Navigate to Execution tab"):
                workflow_page.click_execution_tab()

            test_prompt = "Were there any fraud red flags for Business 94?"
            with allure.step(f"Fill prompt: {test_prompt}"):
                workflow_page.fill_prompt(test_prompt)

            with allure.step("Run workflow"):
                workflow_page.click_run_workflow()

            # Step 17: Verify workflow execution response
            with allure.step("Verify workflow execution response"):
                workflow_page.check_workflow_response()

        finally:
            # Cleanup: Stop workflow, cancel review, delete workflow, and archive workspace
            if workflow_service:
                # Cleanup workflow
                if workflow_uuid:
                    try:
                        with allure.step(f"Cleanup: Stop workflow '{workflow_uuid}'"):
                            workflow_service.stop_workflow(workflow_uuid)
                    except Exception as stop_error:  # pragma: no cover - cleanup best effort
                        allure.attach(
                            str(stop_error),
                            name=f"workflow_stop_warning_{workflow_uuid}",
                            attachment_type=allure.attachment_type.TEXT,
                        )

                    try:
                        with allure.step(f"Cleanup: Cancel review for workflow '{workflow_uuid}'"):
                            workflow_service.cancel_review(workflow_uuid)
                    except Exception as cancel_error:  # pragma: no cover - cleanup best effort
                        allure.attach(
                            str(cancel_error),
                            name=f"workflow_cancel_review_warning_{workflow_uuid}",
                            attachment_type=allure.attachment_type.TEXT,
                        )

                    try:
                        with allure.step(f"Cleanup: Delete workflow '{workflow_uuid}'"):
                            workflow_service.delete_workflow(workflow_uuid)
                    except Exception as cleanup_error:  # pragma: no cover - cleanup best effort
                        allure.attach(
                            str(cleanup_error),
                            name=f"workflow_cleanup_warning_{workflow_uuid}",
                            attachment_type=allure.attachment_type.TEXT,
                        )

                # Cleanup workspace
                if workspace_uuid:
                    try:
                        with allure.step(f"Cleanup: Archive workspace '{workspace_uuid}'"):
                            workflow_service.archive_workspace(workspace_uuid)
                    except Exception as cleanup_error:  # pragma: no cover - cleanup best effort
                        allure.attach(
                            str(cleanup_error),
                            name="workspace_cleanup_warning",
                            attachment_type=allure.attachment_type.TEXT,
                        )
