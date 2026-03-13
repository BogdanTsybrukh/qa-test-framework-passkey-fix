"""Workspace management tests using authenticated UI flows."""

import allure
import pytest
from playwright.sync_api import Page, expect

from qa_test_framework.pages.workspace_page import WorkspacePage


@allure.epic("Workspace Management")
@allure.feature("Workspace Creation")
@pytest.mark.regression
class TestWorkspaceManagement:
    """Test cases for workspace creation and management functionality."""

    @allure.story("Create New Workspace - Happy Path")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    @pytest.mark.ui
    def test_create_workspace_happy_path(self, authenticated_page: Page) -> None:
        """Test successful workspace creation through UI flow.

        This test covers the complete happy path for creating a new workspace:
        1. Generate test data
        2. Click New Workspace button
        3. Fill workspace name (qa-test-{random})
        4. Fill description
        5. Click Workspace policies
        6. Click Create workspace
        7. Confirm creation in popup
        8. Verify workspace appears in the grid

        Args:
            authenticated_page: Authenticated page fixture that auto-navigates to home
        """

        workspace_page = WorkspacePage(authenticated_page)

        # Step 1: Generate test data (authentication already done in fixture)
        with allure.step("Generate test data for workspace creation"):
            workspace_name = workspace_page.generate_workspace_name()
            workspace_description = f"Automated test workspace created for QA validation - {workspace_name}"

            allure.attach(
                f"Name: {workspace_name}\nDescription: {workspace_description}",
                name="Test Data",
                attachment_type=allure.attachment_type.TEXT,
            )

        # Step 2: Execute workspace creation flow
        with allure.step("Execute complete workspace creation workflow"):
            # Click New Workspace button
            workspace_page.click_new_workspace()

            # Fill in workspace details
            workspace_page.fill_workspace_name(workspace_name)
            workspace_page.fill_workspace_description(workspace_description)

            # Navigate through policies and creation
            workspace_page.click_workspace_policies()
            workspace_page.click_create_workspace()

            # Confirm creation in popup
            workspace_page.confirm_workspace_creation()

        # Step 3: Verify workspace creation
        with allure.step("Verify workspace was successfully created"):
            # Wait for workspace to appear in grid
            workspace_page.wait_for_workspace_in_grid(workspace_name)

            # Verify the workspace name in the data grid
            actual_workspace_name = workspace_page.verify_workspace_in_grid(workspace_name)

            # Assert that the created workspace name matches expected
            assert actual_workspace_name == workspace_name, (
                f"Workspace name mismatch. Expected: '{workspace_name}', Actual: '{actual_workspace_name}'"
            )

        # Step 4: Take screenshot for documentation
        with allure.step("Capture final state screenshot"):
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(screenshot, name="Workspace Created Successfully", attachment_type=allure.attachment_type.PNG)

        # Test completion summary
        allure.attach(
            f"""
        Workspace Creation Test Completed Successfully

        Created Workspace Details:
        - Name: {workspace_name}
        - Description: {workspace_description}
        - Status: Successfully created and verified in workspace grid

        Test Steps Executed:
        1. Test data generation
        2. New workspace button click
        3. Workspace name input: {workspace_name}
        4. Workspace description input
        5. Workspace policies button click
        6. Create workspace button click
        7. Popup confirmation click
        8. Workspace verification in grid
        """,
            name="Test Summary",
            attachment_type=allure.attachment_type.TEXT,
        )

    @allure.story("Archive Workspace - Happy Path")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.sanity
    @pytest.mark.ui
    def test_archive_workspace_happy_path(self, authenticated_page: Page) -> None:
        """Test successful workspace archiving through UI flow.

        This test covers the complete happy path for archiving a workspace:
        1. Create a workspace (using existing method)
        2. Click on the created workspace link
        3. Click Archive Workspace button
        4. Confirm archival in popup
        5. Verify workspace is archived (button shows "Unarchive workspace")

        Args:
            authenticated_page: Authenticated page fixture that auto-navigates to home
        """

        workspace_page = WorkspacePage(authenticated_page)

        # Step 1: Create workspace for archiving (authentication already done)
        with allure.step("Create workspace for archiving test"):
            workspace_name = workspace_page.generate_workspace_name()
            workspace_description = f"Workspace to be archived in test - {workspace_name}"

            # Use the complete creation flow method
            workspace_page.create_workspace_flow(workspace_name, workspace_description)

            allure.attach(
                f"Created workspace for archiving: {workspace_name}",
                name="Test Setup",
                attachment_type=allure.attachment_type.TEXT,
            )

        # Step 2: Click on the workspace link to open it
        with allure.step(f"Click on workspace link: {workspace_name}"):
            workspace_link = authenticated_page.locator(f'a[aria-label="{workspace_name}"]')
            expect(workspace_link).to_be_visible()
            workspace_link.click()

            allure.attach(
                f"Clicked on workspace: {workspace_name}",
                name="Navigation",
                attachment_type=allure.attachment_type.TEXT,
            )

        # Step 3: Archive the workspace
        with allure.step("Execute workspace archiving workflow"):
            # Click Archive Workspace button
            workspace_page.click_archive_workspace()

            # Confirm archival in popup
            workspace_page.confirm_archive()

        # Step 4: Verify unarchive button is visible
        with allure.step("Verify workspace shows as archived"):
            archived_button = authenticated_page.locator(workspace_page.archived_button_selector)
            expect(archived_button).to_be_visible(timeout=20000)

            allure.attach(
                "Workspace successfully archived - 'Unarchive workspace' button is visible",
                name="Archive Status",
                attachment_type=allure.attachment_type.TEXT,
            )

        # Step 5: Take screenshot for documentation
        with allure.step("Capture final archived state screenshot"):
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(screenshot, name="Workspace Archived Successfully", attachment_type=allure.attachment_type.PNG)

        # Test completion summary
        allure.attach(
            f"""
        Workspace Archiving Test Completed Successfully

        Archived Workspace Details:
        - Name: {workspace_name}
        - Description: {workspace_description}
        - Status: Successfully archived and verified

        Test Steps Executed:
        1. Workspace creation: {workspace_name}
        2. Workspace link click
        3. Archive Workspace button click
        4. Archive confirmation click
        5. Verified "Unarchive workspace" button
        """,
            name="Test Summary",
            attachment_type=allure.attachment_type.TEXT,
        )
