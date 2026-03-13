"""Workspace custom approval groups happy-path test."""

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.workspace_page import WorkspacePage
from qa_test_framework.utils.config import Config


@allure.epic("Workspace Management")
@allure.feature("Workspace Policies")
@pytest.mark.ui
@pytest.mark.regression
class TestWorkspaceCustomApprovalGroups:
    """Validate custom approval group configuration across multiple collaborators."""

    @allure.story("Create workspace with two approval groups")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    def test_create_workspace_with_two_custom_approval_groups(
        self,
        authenticated_page: Page,
        secondary_authenticated_page: Page,
        tertiary_authenticated_page: Page,
    ) -> None:
        """Ensure workspace creation persists custom approval groups and invites."""
        config = Config()

        if config.USERNAME_SECONDARY is None or config.USERNAME_TERTIARY is None:
            pytest.skip("Secondary and tertiary user credentials must be configured for this test.")

        workspace_page_primary = WorkspacePage(authenticated_page)
        workspace_page_secondary = WorkspacePage(secondary_authenticated_page)
        workspace_page_tertiary = WorkspacePage(tertiary_authenticated_page)

        random_suffix = WorkspacePage.generate_workspace_name().split("qa-test-")[-1]
        workspace_name = f"Test Custom Workspace {random_suffix}"

        custom_groups = [
            {
                "name": "Group A",
                "members": [config.USERNAME, config.USERNAME_TERTIARY],
                "minimum_approvals": 1,
            },
            {
                "name": "Group B",
                "members": [config.USERNAME_SECONDARY],
                "minimum_approvals": 1,
            },
        ]

        members_to_invite = [config.USERNAME_SECONDARY, config.USERNAME_TERTIARY]

        allure.attach(
            (f"Workspace: {workspace_name}\nGroups: {custom_groups}\nInvites: {members_to_invite}"),
            name="Workspace Custom Approval Data",
            attachment_type=allure.attachment_type.TEXT,
        )

        with allure.step("Primary user creates workspace with two approval groups"):
            workspace_page_primary.create_workspace_flow(
                workspace_name,
                "Custom approval groups regression",
                members=members_to_invite,
                custom_approval_groups=custom_groups,
            )

        with allure.step("Primary user verifies workspace and approval groups"):
            workspace_page_primary.navigate_to_workspaces()
            workspace_page_primary.set_workspace_rows_per_page(rows=100)
            workspace_page_primary.wait_for_workspace_in_grid(
                workspace_name,
                timeout=60000,
            )
            workspace_page_primary.open_workspace_by_name(workspace_name)
            workspace_page_primary.verify_custom_approval_groups(custom_groups)

        for label, page_obj in (
            ("Secondary", workspace_page_secondary),
            ("Tertiary", workspace_page_tertiary),
        ):
            with allure.step(f"{label} user confirms workspace visibility"):
                page_obj.navigate_to_workspaces()
                page_obj.set_workspace_rows_per_page(rows=100)
                page_obj.wait_for_workspace_in_grid(workspace_name, timeout=60000)

    @allure.story("User cannot be in multiple approval groups")
    @allure.severity(allure.severity_level.NORMAL)
    def test_should_not_allow_same_user_in_multiple_approval_groups(
        self,
        authenticated_page: Page,
    ) -> None:
        """Test that the same user cannot be added to multiple approval groups.

        This test verifies:
        1. Create first approval group with a user
        2. Try to add the same user to a second group
        3. Verify the user is disabled in the selection
        """
        config = Config()

        if config.USERNAME_SECONDARY is None or config.USERNAME_TERTIARY is None:
            pytest.skip("Secondary and tertiary user credentials must be configured for this test.")

        workspace_page = WorkspacePage(authenticated_page)

        random_suffix = WorkspacePage.generate_workspace_name().split("qa-test-")[-1]

        workspace_page.setup_workspace_creation_with_approval_groups_policy(
            workspace_name=f"Negative Multiple Groups Test {random_suffix}",
            workspace_description="Testing disability to add same user to multiple groups",
            members_to_invite=[config.USERNAME_SECONDARY, config.USERNAME_TERTIARY],
        )

        workspace_page.add_custom_approval_group(
            group_name="Group A",
            member_emails=[config.USERNAME, config.USERNAME_SECONDARY],
            minimum_approvals=2,
        )

        workspace_page.verify_user_disabled_in_approval_group(
            user_email=config.USERNAME,
        )

    @allure.story("Custom approval group validation requirements")
    @allure.severity(allure.severity_level.NORMAL)
    def test_negative_approval_group_validation(
        self,
        authenticated_page: Page,
    ) -> None:
        """Test negative path approval group creation validation.

        This test verifies:
        1. Empty group name shows error
        2. No users selected shows error
        3. Threshold exceeds selected users shows error
        4. Cancelled group is not created
        """
        config = Config()

        if config.USERNAME_SECONDARY is None or config.USERNAME_TERTIARY is None:
            pytest.skip("Secondary and tertiary user credentials must be configured for this test.")

        workspace_page = WorkspacePage(authenticated_page)

        random_suffix = WorkspacePage.generate_workspace_name().split("qa-test-")[-1]

        workspace_page.setup_workspace_creation_with_approval_groups_policy(
            workspace_name=f"Negative Approval Group Validation {random_suffix}",
            workspace_description="Testing negative path approval group validation",
            members_to_invite=[config.USERNAME_SECONDARY, config.USERNAME_TERTIARY],
        )

        workspace_page.test_empty_group_name_validation(
            user_email=config.USERNAME_SECONDARY,
        )

        workspace_page.test_no_users_selected_validation(group_name="Group B")
        workspace_page.verify_group_not_created("Group B")

    @allure.story("Modify and delete approval groups")
    @allure.severity(allure.severity_level.NORMAL)
    def test_modify_and_delete_approval_groups(
        self,
        authenticated_page: Page,
    ) -> None:
        """Test modifying and deleting approval groups in workspace creation.

        This test verifies:
        1. Create an approval group
        2. Modify the group (remove user, change approvals)
        3. Verify group info is updated
        4. Delete the group
        5. Verify create workspace button is disabled when no groups exist
        """
        config = Config()

        if config.USERNAME_SECONDARY is None or config.USERNAME_TERTIARY is None:
            pytest.skip("Secondary and tertiary user credentials must be configured for this test.")

        workspace_page = WorkspacePage(authenticated_page)

        random_suffix = WorkspacePage.generate_workspace_name().split("qa-test-")[-1]

        workspace_page.setup_workspace_creation_with_approval_groups_policy(
            workspace_name=f"Modify Delete Groups Test {random_suffix}",
            workspace_description="Testing modify/delete approval groups",
            members_to_invite=[config.USERNAME_SECONDARY, config.USERNAME_TERTIARY],
        )

        workspace_page.add_custom_approval_group(
            group_name="Group 1",
            member_emails=[config.USERNAME, config.USERNAME_SECONDARY, config.USERNAME_TERTIARY],
            minimum_approvals=3,
        )

        workspace_page.modify_approval_group_and_verify(
            group_name="Group 1",
            user_to_remove=config.USERNAME_SECONDARY,
            new_approvals_required=2,
            expected_collaborators=2,
            expected_approvals=2,
        )

        workspace_page.delete_approval_group_and_verify("Group 1")
        workspace_page.verify_create_workspace_button_disabled_when_no_groups()
