"""Integration tests for OpenAI connector creation."""

from typing import Any

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.integrations_page import IntegrationsPage
from qa_test_framework.services.agentic_ai_workflow_service import (
    AgenticAIWorkflowService,
)
from qa_test_framework.utils.config import Config
from tests.utils.test_helpers import generate_unique_suffix


@allure.epic("Integrations Management")
@allure.feature("OpenAI Integration")
@pytest.mark.regression
class TestOpenAIIntegration:
    """Test cases for creating and verifying OpenAI integration."""

    @allure.story("Create and Verify OpenAI Integration")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    @pytest.mark.ui
    def test_create_openai_integration(self, authenticated_page: Page) -> None:
        """Test successful creation of OpenAI integration through UI flow.

        This test covers the complete flow for creating an OpenAI integration:
        1. Navigate to Integrations tab
        2. Click New integration
        3. Select LLM connector type
        4. Select OpenAI
        5. Fill in configuration details
        6. Save configuration
        7. Verify integration in grid
        8. Open details drawer and verify all fields

        Args:
            authenticated_page: Authenticated page fixture that auto-navigates to home
        """
        integration_name = None
        integrations_page = None

        try:
            integrations_page = IntegrationsPage(authenticated_page)

            # Generate unique suffix for test data
            suffix = generate_unique_suffix()

            # Test data with unique suffix (only for name)
            integration_name = f"OpenAI GPT 4o HR {suffix}"
            integration_description = "GPT Query Rewriter."
            api_key = Config.OPENAI_API_KEY
            model = "gpt-4o"
            max_tokens = "4000"
            prompt = "Rules: you are a query rewriter. output the business name, in the format business name with the whole thing in quotes"
            integration_type = "LLM"

            # Attach test data to Allure
            allure.attach(
                f"Integration Name: {integration_name}\nDescription: {integration_description}\nModel: {model}\nMax Tokens: {max_tokens}\nPrompt: {prompt}",
                name="Test Data",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Create OpenAI integration using happy path
            integrations_page.create_openai_integration_happy_path(
                integration_name=integration_name,
                integration_description=integration_description,
                api_key=api_key,
                model=model,
                max_tokens=max_tokens,
                prompt=prompt,
            )

            # Verify integration in grid and drawer
            integrations_page.verify_openai_integration_complete(
                integration_name=integration_name,
                integration_description=integration_description,
                integration_type=integration_type,
                model=model,
                max_tokens=max_tokens,
                prompt=prompt,
            )

        finally:
            # Cleanup: Delete the integration (teardown)
            if integration_name and integrations_page:
                try:
                    with allure.step(f"Cleanup: Delete integration '{integration_name}'"):
                        integrations_page.click_integrations_tab()
                        integrations_page.delete_integration(integration_name)
                except Exception as cleanup_error:
                    print(f"[WARNING] Failed to cleanup integration '{integration_name}': {cleanup_error}")
                    allure.attach(
                        f"Cleanup failed for integration '{integration_name}': {cleanup_error!s}",
                        name="Cleanup Warning",
                        attachment_type=allure.attachment_type.TEXT,
                    )

    @allure.story("Share OpenAI Integration with Workspace")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    @pytest.mark.ui
    def test_share_openai_integration_with_workspace(
        self,
        authenticated_page: Page,
        authenticated_session: dict[str, Any],
    ) -> None:
        """Test sharing OpenAI integration with agentic workspace.

        This test covers:
        1. Create agentic workspace via API
        2. Create OpenAI integration
        3. Select integration in grid
        4. Click Share with workspaces
        5. Select workspace in modal
        6. Click Share
        7. Verify success message
        8. Verify workspace link in drawer

        Args:
            authenticated_page: Authenticated page fixture
            authenticated_session: Authenticated session with context for API calls
        """
        integration_name = None
        integrations_page = None
        workflow_service = None
        workspace_uuid = None

        try:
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

            integrations_page = IntegrationsPage(authenticated_page)

            # Generate unique suffix for test data
            suffix = generate_unique_suffix()

            # Test data
            integration_name = f"OpenAI GPT 4o HR {suffix}"
            integration_description = "GPT Query Rewriter."
            api_key = Config.OPENAI_API_KEY
            model = "gpt-4o"
            max_tokens = "4000"
            prompt = "Rules: you are a query rewriter. output the business name, in the format business name with the whole thing in quotes"

            # Attach test data to Allure
            allure.attach(
                f"Integration Name: {integration_name}\n"
                f"Description: {integration_description}\n"
                f"Workspace Name: {workspace_name}\n"
                f"Model: {model}\n"
                f"Max Tokens: {max_tokens}",
                name="Test Data",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Step 2: Refresh page to sync UI
            with allure.step("Refresh page to sync UI"):
                authenticated_page.reload()

            # Step 1: Create OpenAI integration
            with allure.step("Create OpenAI integration"):
                integrations_page.create_openai_integration_happy_path(
                    integration_name=integration_name,
                    integration_description=integration_description,
                    api_key=api_key,
                    model=model,
                    max_tokens=max_tokens,
                    prompt=prompt,
                )

            # Step 3: Share integration with workspace
            # Note: share_integration_with_workspace will ensure we're on Integrations page
            # and wait for integration to appear in grid
            with allure.step("Share integration with workspace"):
                integrations_page.share_integration_with_workspace(
                    integration_name=integration_name,
                    workspace_name=workspace_name,
                )

            # Step 4: Verify workspace link in drawer
            with allure.step("Open integration drawer and verify workspace link"):
                integrations_page.click_three_dots_menu(integration_name)
                integrations_page.verify_workspace_link_in_drawer(workspace_name)

        finally:
            # Cleanup: Delete the integration and archive workspace (teardown)
            if integration_name and integrations_page:
                try:
                    with allure.step(f"Cleanup: Delete integration '{integration_name}'"):
                        integrations_page.click_integrations_tab()
                        integrations_page.delete_integration(integration_name)
                except Exception as cleanup_error:
                    print(f"[WARNING] Failed to cleanup integration '{integration_name}': {cleanup_error}")
                    allure.attach(
                        f"Cleanup failed for integration '{integration_name}': {cleanup_error!s}",
                        name="Cleanup Warning",
                        attachment_type=allure.attachment_type.TEXT,
                    )

            # Cleanup workspace
            if workflow_service and workspace_uuid:
                try:
                    with allure.step(f"Cleanup: Archive workspace '{workspace_uuid}'"):
                        workflow_service.archive_workspace(workspace_uuid)
                except Exception as cleanup_error:  # pragma: no cover - cleanup best effort
                    allure.attach(
                        str(cleanup_error),
                        name="workspace_cleanup_warning",
                        attachment_type=allure.attachment_type.TEXT,
                    )
