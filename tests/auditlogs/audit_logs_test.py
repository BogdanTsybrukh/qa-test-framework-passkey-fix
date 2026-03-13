"""Workspace audit logs tests using authenticated UI flows."""

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.audit_log_page import AuditLogPage
from qa_test_framework.pages.workspace_page import WorkspacePage


@allure.epic("Trust")
@allure.feature("Audit Logs")
@pytest.mark.regression
class TestWorkspaceAuditLogs:
    """Test cases for workspace audit logs functionality."""

    @allure.story("Audit Log Verification - Create Workspace Entry")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    @pytest.mark.ui
    def test_audit_log_create_workspace_entry_and_filtering(self, authenticated_page: Page) -> None:
        """Test workspace creation audit log entry and filtering functionality.

        This test covers the complete audit log workflow:
        1. Create a random workspace
        2. Navigate to the created workspace
        3. Click on Audit Log tab
        4. Verify Create Workspace audit entry exists with correct data
        5. Apply filter for Create Workspace actions
        6. Verify filter chip appears
        7. Verify filtered results still show the Create Workspace entry

        Args:
            authenticated_page: Authenticated page fixture that auto-navigates to home
        """

        workspace_page = WorkspacePage(authenticated_page)

        # Step 1: Create a random workspace for audit log testing
        with allure.step("Create random workspace for audit log verification"):
            workspace_name = workspace_page.create_random_workspace()

            allure.attach(
                f"Created workspace: {workspace_name}",
                name="Workspace Created",
                attachment_type=allure.attachment_type.TEXT,
            )

        # Step 2: Navigate to the created workspace
        with allure.step("Navigate to the created workspace"):
            workspace_page.navigate_to_workspace(workspace_name)

        # Step 3: Access the Audit Log tab
        with allure.step("Navigate to Audit Log tab"):
            workspace_page.click_audit_log_tab()

        # Step 4: Verify the Create Workspace audit log entry
        with allure.step("Verify Create Workspace audit log entry"):
            workspace_page.verify_create_workspace_audit_entry()

        # Step 5: Apply audit log filtering
        with allure.step("Apply Create Workspace filter"):
            # Click filter button
            workspace_page.click_filter_button()

            # Select Create Workspace from action filter
            workspace_page.select_create_workspace_filter()

            # Close the filter popup
            workspace_page.close_filter_popup()

        # Step 6: Verify filter chip appears
        with allure.step("Verify filter chip appears with correct text"):
            workspace_page.verify_filter_chip()

        # Step 7: Verify filtered audit log still shows Create Workspace entry
        with allure.step("Verify filtered audit log displays correct entry"):
            workspace_page.verify_filtered_audit_log()

        # Step 8: Take final screenshot for documentation
        with allure.step("Capture final audit log state screenshot"):
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(screenshot, name="Audit Log Test Completed Successfully", attachment_type=allure.attachment_type.PNG)

        # Test completion summary
        allure.attach(
            f"""
        Audit Log Test Completed Successfully

        Workspace Details:
        - Name: {workspace_name}
        - Status: Successfully created and audit logged

        Audit Log Verification Steps Completed:
        1. Random workspace creation: {workspace_name}
        2. Navigation to workspace
        3. Audit log tab access
        4. Create Workspace audit entry verification:
           - User: Okta User
           - Activity: Create Workspace
           - Timestamp: 10/13/2025 (today)
           - Status: Success (green circle)
        5. Filter button click
        6. Create Workspace filter selection
        7. Filter popup closure
        8. Filter chip verification: "Action Type - Create Workspace"
        9. Filtered audit log verification

        All audit log functionality verified successfully including:
        - Audit entry creation and display
        - Filtering capabilities
        - Filter chip display
        - Filtered results accuracy
        """,
            name="Test Summary",
            attachment_type=allure.attachment_type.TEXT,
        )

    @allure.story("Organization Audit Log Verification - Create Workspace Entry")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    @pytest.mark.ui
    def test_organization_audit_log_create_workspace_entry_and_filtering(self, authenticated_page: Page) -> None:
        """Test organization-level audit log entry and filtering functionality.

        This test covers the complete organization audit log workflow:
        1. Create a random workspace
        2. Navigate to organization-level Audit Log from main menu
        3. Verify Create Workspace audit entry exists with correct data
        4. Apply filter for Create Workspace actions
        5. Verify filter chip appears
        6. Verify filtered results still show the Create Workspace entry

        Args:
            authenticated_page: Authenticated page fixture that auto-navigates to home
        """

        workspace_page = WorkspacePage(authenticated_page)

        # Step 1: Create a random workspace for organization audit log testing
        with allure.step("Create random workspace for organization audit log verification"):
            workspace_name = workspace_page.create_random_workspace()

            allure.attach(
                f"Created workspace for organization audit test: {workspace_name}",
                name="Organization Test Workspace Created",
                attachment_type=allure.attachment_type.TEXT,
            )

        # Step 2: Navigate to organization-level Audit Log
        with allure.step("Navigate to organization Audit Log from main menu"):
            workspace_page.navigate_to_organization_audit_log()

        # Step 3: Verify the Create Workspace audit log entry in organization logs
        with allure.step("Verify Create Workspace audit entry in organization logs"):
            workspace_page.verify_organization_create_workspace_audit_entry(workspace_name)

        # Step 4: Apply audit log filtering at organization level
        with allure.step("Apply Create Workspace filter in organization audit log"):
            # Click filter button
            workspace_page.click_filter_button()

            # Select Create Workspace from action filter
            workspace_page.select_create_workspace_filter()

            # Close the filter popup
            workspace_page.close_filter_popup()

        # Step 5: Verify filter chip appears
        with allure.step("Verify filter chip appears with correct text in organization view"):
            workspace_page.verify_filter_chip()

        # Step 6: Verify filtered organization audit log still shows Create Workspace entry
        with allure.step("Verify organization filtered audit log displays correct entry"):
            workspace_page.verify_organization_filtered_audit_log(workspace_name)

        # Step 7: Take final screenshot for documentation
        with allure.step("Capture final organization audit log state screenshot"):
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(
                screenshot,
                name="Organization Audit Log Test Completed Successfully",
                attachment_type=allure.attachment_type.PNG,
            )

        # Test completion summary
        allure.attach(
            f"""
        Organization Audit Log Test Completed Successfully

        Workspace Details:
        - Name: {workspace_name}
        - Status: Successfully created and logged in organization audit

        Organization Audit Log Verification Steps Completed:
        1. Random workspace creation: {workspace_name}
        2. Navigation to organization-level Audit Log via main menu
        3. Create Workspace audit entry verification:
           - User: (Flexible - any valid user)
           - Activity: Create Workspace
           - Timestamp: (Today's date with valid format)
           - Status: Success (green circle)
        4. Filter button click
        5. Create Workspace filter selection
        6. Filter popup closure
        7. Filter chip verification: "Action Type - Create Workspace"
        8. Filtered organization audit log verification

        All organization audit log functionality verified successfully including:
        - Organization-level audit entry creation and display
        - Organization filtering capabilities
        - Filter chip display
        - Filtered results accuracy
        - Menu navigation to organization audit logs
        """,
            name="Organization Test Summary",
            attachment_type=allure.attachment_type.TEXT,
        )

    @allure.story("Audit log login entry excludes password information")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.ui
    @pytest.mark.sanity
    def test_audit_log_login_entry_excludes_password(self, authenticated_page: Page) -> None:
        """Ensure login audit log entries do not expose password information."""
        audit_log_page = AuditLogPage(authenticated_page)

        with allure.step("Navigate to organization audit log"):
            audit_log_page.navigate()

        with allure.step("Open Log In audit log entry details"):
            audit_log_page.open_activity_details("Log In")

        with allure.step("Validate details panel excludes password"):
            audit_log_page.assert_details_exclude_password()

        with allure.step("Validate JSON payload excludes password"):
            audit_log_page.open_json_tab()
            audit_log_page.assert_json_excludes_password()
