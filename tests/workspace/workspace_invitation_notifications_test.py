"""Workspace invitation notifications tests."""

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.notifications_panel import NotificationsPanel
from qa_test_framework.pages.workspace_page import WorkspacePage
from qa_test_framework.utils.config import Config


@allure.epic("Workspace Management")
@allure.feature("Workspace Invitations")
@pytest.mark.regression
@pytest.mark.ui
class TestWorkspaceInvitations:
    """Tests covering workspace invitation notification flows."""

    @allure.story("Collaborator receives workspace invitation notification")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    def test_workspace_invite_notification_flow(
        self,
        authenticated_page: Page,
        secondary_authenticated_page: Page,
        config: Config,
    ) -> None:
        """Validate that invited collaborators receive notifications and can accept workspace invitations."""
        if not (config.USERNAME_SECONDARY and config.PASSWORD_SECONDARY and config.PASSKEY_SECONDARY):
            pytest.skip("Secondary user credentials are required for this test.")

        primary_workspace_page = WorkspacePage(authenticated_page)
        collaborator_email = config.USERNAME_SECONDARY

        with allure.step("Prepare workspace details and invite collaborator"):
            workspace_name = primary_workspace_page.generate_workspace_name()
            workspace_description = f"Automated workspace with collaborator invite - {workspace_name}"
            allure.attach(
                f"Workspace: {workspace_name}\nDescription: {workspace_description}\nCollaborator: {collaborator_email}",
                name="Workspace Invite Test Data",
                attachment_type=allure.attachment_type.TEXT,
            )

        with allure.step("Create workspace and invite collaborator"):
            primary_workspace_page.click_new_workspace()
            primary_workspace_page.fill_workspace_name(workspace_name)
            primary_workspace_page.fill_workspace_description(workspace_description)
            primary_workspace_page.add_workspace_member(collaborator_email)
            primary_workspace_page.select_analytics_workspace_type()
            primary_workspace_page.click_workspace_policies()
            primary_workspace_page.click_create_workspace()
            primary_workspace_page.confirm_workspace_creation()
            primary_workspace_page.wait_for_workspace_in_grid(workspace_name)

        secondary_workspace_page = WorkspacePage(secondary_authenticated_page)
        notifications_panel = NotificationsPanel(secondary_authenticated_page)

        with allure.step("Open notifications and verify workspace created notification"):
            secondary_authenticated_page.wait_for_timeout(2000)
            notifications_panel.open_panel()
            notifications_panel.verify_workspace_created_notification(workspace_name)
            notifications_panel.page.keyboard.press("Escape")

        with allure.step("Verify workspace appears for invited collaborator"):
            secondary_authenticated_page.wait_for_timeout(2000)
            secondary_workspace_page.navigate_to_workspaces()
            secondary_workspace_page.set_workspace_rows_per_page(rows=100)
            secondary_workspace_page.wait_for_workspace_in_grid(workspace_name, timeout=60000)
            secondary_workspace_page.verify_workspace_row_details(
                workspace_name,
                expected_type="Analytics & ML",
            )
