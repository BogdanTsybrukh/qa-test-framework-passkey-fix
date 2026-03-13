"""Integration tests for Azure AI Search Retriever connector creation."""

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.integrations_page import IntegrationsPage
from qa_test_framework.utils.config import Config
from tests.utils.test_helpers import generate_unique_suffix


@allure.epic("Integrations Management")
@allure.feature("Azure AI Search Integration")
@pytest.mark.regression
class TestAzureAISearchIntegration:
    """Test cases for creating and verifying Azure AI Search Retriever integration."""

    @allure.story("Create and Verify Azure AI Search Retriever Integration")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    @pytest.mark.ui
    def test_create_azure_ai_search_integration(self, authenticated_page: Page) -> None:
        """Test successful creation of Azure AI Search Retriever integration through UI flow.

        This test covers the complete flow for creating an Azure AI Search integration:
        1. Navigate to Integrations tab
        2. Click New integration
        3. Select Data connector type
        4. Select Azure AI Search Retriever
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
            api_key = Config.AZUREAI_API_KEY
            if not api_key or not api_key.strip():
                pytest.skip("AZUREAI_API_KEY not configured; skipping Azure AI Search integration test.")
            api_key = api_key.strip()

            integrations_page = IntegrationsPage(authenticated_page)

            # Generate unique suffix for test data
            suffix = generate_unique_suffix()

            # Test data with unique suffix (only for name)
            integration_name = f"HR RAG Search {suffix}"
            integration_description = "Connector for HR reporting search"
            api_version = "2024-05-01-preview"
            # Index Name and Search Service Name should remain precise without suffix
            index_name = "hr-rag-index"
            search_service_name = "hr-reporting-azuresearch"
            integration_type = "Data connector"

            # Attach test data to Allure
            allure.attach(
                f"Integration Name: {integration_name}\n"
                f"Description: {integration_description}\n"
                f"Index Name: {index_name}\n"
                f"Search Service: {search_service_name}",
                name="Test Data",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Create Azure AI Search integration using happy path
            integrations_page.create_azure_ai_search_integration_happy_path(
                integration_name=integration_name,
                integration_description=integration_description,
                api_key=api_key,
                api_version=api_version,
                index_name=index_name,
                search_service_name=search_service_name,
            )

            # Verify integration in grid and drawer
            integrations_page.verify_azure_ai_search_integration_complete(
                integration_name=integration_name,
                integration_description=integration_description,
                integration_type=integration_type,
                api_version=api_version,
                index_name=index_name,
                search_service_name=search_service_name,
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
