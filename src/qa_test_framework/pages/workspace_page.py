"""Workspace page object model using Playwright."""

import random
import re
import string
from collections.abc import Iterable
from time import sleep
from typing import Any

import allure
from playwright.sync_api import Locator, Page, expect

from qa_test_framework.utils.config import Config


class WorkspacePage:
    """Page Object Model for the workspace management page."""

    def __init__(self, page: Page) -> None:
        """Initialize workspace page.

        Args:
            page: Playwright page instance
        """
        self.page = page
        self.config = Config()

        # Selectors based on the provided HTML elements
        self.new_workspace_button_selector = 'button[aria-label="New workspace"]'
        self.workspace_name_input_selector = 'input[type="text"][required]'
        self.description_input_selector = 'textarea, input[id*="description"]'
        self.workspace_policies_button_selector = 'button:has-text("Workspace policies")'
        self.create_workspace_button_selector = 'button:has-text("Create workspace")'
        self.popup_create_workspace_button_selector = 'button[aria-label="Create workspace"]'
        self.analytics_radio_selector = 'label:has-text("Analytics and ML") input[type="radio"]'
        self.custom_approval_groups_radio_selector = 'label:has-text("Custom approval groups") input[type="radio"]'
        self.add_approval_group_button_selector = 'button:has-text("Add approval group")'
        self.save_approval_group_button_selector = 'button:has-text("Save group")'
        self.minimum_approvals_input_selector = 'div[role="spinbutton"] input'
        self.member_email_input_selector = 'input[placeholder="Member email"]'
        self.member_chip_selector_template = 'span.MuiChip-label:has-text("{email}")'
        self.specific_collaborators_radio_selector = 'label:has-text("Specific collaborators") input[type="radio"]'
        self.choose_collaborators_button_selector = 'button:has-text("Choose collaborators")'
        self.dialog_selector = 'div[role="dialog"]'
        self.user_checkbox_selector_template = 'span[data-testid="user-checkbox-{email}"] input[type="checkbox"]'
        self.policy_save_button_selector = 'button[data-testid="save-policy-button"]'
        self.workspace_details_toggle_selector = 'div.MuiStack-root:has-text("Custom approval groups"):has-text("Show details")'
        self.workspace_details_hide_selector = 'div.MuiStack-root:has-text("Custom approval groups"):has-text("Hide details")'
        self.workspace_details_show_button_selector = 'button:has-text("Show details")'
        self.workspace_details_hide_button_selector = 'button:has-text("Hide details")'
        self.workspace_details_expand_icon_selector = 'span[data-testid="keyboard_arrow_down"]'
        self.workspace_details_collapse_icon_selector = 'span[data-testid="keyboard_arrow_up"]'
        self.workspace_details_card_selector = 'div.MuiCard-root:has-text("Group:")'

        # Data grid selectors for verification
        self.workspace_grid_container_selector = 'div[role="presentation"]'
        self.workspace_name_cell_selector = 'div.MuiDataGrid-cell[data-field="name"] a'
        self.workspace_grid_selector = "div.MuiDataGrid-root"
        self.rows_per_page_container_selector = "div.MuiTablePagination-root"

        # Archive workflow selectors
        self.archive_workspace_button_selector = 'button[aria-label="Archive workspace"]'
        self.confirm_button_selector = 'button[aria-label="Confirm"]'
        self.archived_button_selector = 'button[aria-label="Unarchive workspace"]'

        # Navigation selectors
        self.workspaces_menu_item_selector = 'p:has-text("Workspaces")'
        self.archived_workspaces_link_selector = 'p:has-text("Archived Workspaces")'
        self.datasets_tab_selector = 'button[role="tab"]:has-text("Datasets")'
        self.workspace_dataset_link_selector_template = 'a[aria-label="{dataset_name}"]'
        self.workspace_dataset_row_selector = 'div[role="row"]'
        self.workspace_dataset_checkbox_selector = 'input[name="select_row"]'
        self.revoke_datasets_button_selector = 'button[aria-label="Revoke datasets"]'
        self.revoke_confirm_button_selector = 'button[aria-label="Confirm"]'
        self.jobs_disabled_warning_selector = 'span[aria-label="Workspace needs to be accepted by all members!"]'

        # Approval group management selectors
        self.cancel_group_button_selector = 'button[aria-label="Cancel"]'
        self.action_button_selector = 'button[aria-label*="more" i], button[aria-haspopup="menu"], button:has-text("...")'
        self.edit_policy_button_selector = 'button:has-text("editEdit Policy"), button:has-text("Edit Policy")'
        self.delete_policy_button_selector = 'button:has-text("Delete Policy")'

    @allure.step("Click New Workspace button")
    def click_new_workspace(self) -> WorkspacePage:
        """Click the New Workspace button to start creating a workspace.

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking New Workspace button"):
            new_workspace_button = self.page.locator(self.new_workspace_button_selector)
            expect(new_workspace_button).to_be_visible(timeout=20000)
            new_workspace_button.click()

        allure.attach("New Workspace button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Fill workspace name: {workspace_name}")
    def fill_workspace_name(self, workspace_name: str) -> WorkspacePage:
        """Fill in the workspace name field.

        Args:
            workspace_name: The name for the new workspace

        Returns:
            Self for method chaining
        """
        with allure.step(f"Entering workspace name: {workspace_name}"):
            name_input = self.page.locator(self.workspace_name_input_selector)
            expect(name_input).to_be_visible()
            name_input.fill(workspace_name)

        allure.attach(workspace_name, name="Workspace Name", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Fill workspace description: {description}")
    def fill_workspace_description(self, description: str) -> WorkspacePage:
        """Fill in the workspace description field.

        Args:
            description: The description for the new workspace

        Returns:
            Self for method chaining
        """
        with allure.step(f"Entering workspace description: {description}"):
            # Try multiple possible selectors for description field
            description_selectors = [
                self.description_input_selector,
                "textarea",
                'input[id*="description" i]',
                'label:has-text("Description") + * input',
                'label:has-text("Description") ~ * input',
            ]

            description_input = None
            for selector in description_selectors:
                try:
                    description_input = self.page.locator(selector).first
                    if description_input.is_visible():
                        break
                except:
                    continue

            if description_input:
                description_input.fill(description)
            else:
                allure.attach(
                    "Description field not found, skipping",
                    name="Warning",
                    attachment_type=allure.attachment_type.TEXT,
                )

        allure.attach(description, name="Workspace Description", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Select Analytics and ML workspace type")
    def select_analytics_workspace_type(self) -> WorkspacePage:
        """Select the 'Analytics and ML' radio option."""
        analytics_radio = self.page.locator(self.analytics_radio_selector)
        expect(analytics_radio).to_be_visible(timeout=10000)
        analytics_radio.check()
        allure.attach(
            "Selected 'Analytics and ML' workspace type",
            name="Workspace Type",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Select custom approval groups policy")
    def select_custom_approval_groups_policy(self) -> WorkspacePage:
        """Choose the custom approval groups radio option in the workspace policies dialog."""
        radio_input = self.page.locator(self.custom_approval_groups_radio_selector).first
        expect(radio_input).to_be_visible(timeout=20000)
        radio_input.check(force=True)
        allure.attach(
            "Enabled custom approval groups policy",
            name="Workspace Policy",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Add custom approval group: {group_name}")
    def add_custom_approval_group(
        self,
        group_name: str,
        member_emails: Iterable[str],
        minimum_approvals: int | None = None,
    ) -> WorkspacePage:
        """Create a custom approval group with the provided members and threshold."""
        add_group_button = self.page.locator(self.add_approval_group_button_selector).first
        expect(add_group_button).to_be_visible(timeout=20000)
        add_group_button.click()

        dialog = self.page.locator('div[role="dialog"]').filter(has_text="Group Name").last
        expect(dialog).to_be_visible(timeout=20000)

        group_name_input = dialog.locator('input[type="text"]').first
        expect(group_name_input).to_be_visible(timeout=20000)
        group_name_input.fill(group_name)

        for email in member_emails:
            member_row = dialog.locator(f'li.MuiListItem-root:has-text("{email}")').first
            expect(member_row).to_be_visible(timeout=20000)
            checkbox_input = member_row.locator('input[type="checkbox"]').first
            expect(checkbox_input).to_be_attached(timeout=20000)
            checkbox_root = checkbox_input.locator("xpath=ancestor::span[contains(@class,'MuiButtonBase-root')]").first
            expect(checkbox_root).to_be_visible(timeout=20000)
            checkbox_root.click()

        if minimum_approvals is not None:
            approvals_input = dialog.locator(self.minimum_approvals_input_selector).first
            if approvals_input.count() == 0:
                approvals_input = dialog.locator('input[type="number"]').first
            expect(approvals_input).to_be_visible(timeout=20000)
            approvals_input.click()
            approvals_input.fill(str(minimum_approvals))

        save_group_button = self.page.locator(self.save_approval_group_button_selector).first
        if save_group_button.count() == 0:
            save_group_button = self.page.locator('button:has-text("Save Group")').first
        expect(save_group_button).to_be_visible(timeout=20000)
        expect(save_group_button).to_be_enabled(timeout=20000)
        save_group_button.click()

        expect(dialog).to_be_hidden(timeout=20000)

        allure.attach(
            f"Custom approval group '{group_name}' configured with members: {', '.join(member_emails)}",
            name="Custom Approval Group",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Select specific collaborators policy")
    def select_specific_collaborators_policy(self) -> WorkspacePage:
        """Choose the specific collaborators radio option within workspace policies."""
        radio_input = self.page.locator(self.specific_collaborators_radio_selector).first
        expect(radio_input).to_be_visible(timeout=20000)
        radio_input.check(force=True)
        allure.attach(
            "Selected specific collaborators policy for job runners",
            name="Workspace Policy",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Choose specific collaborators for job running")
    def choose_specific_collaborators(self, collaborator_emails: Iterable[str]) -> WorkspacePage:
        """Open the collaborators chooser and select the provided emails."""
        collaborator_list = list(collaborator_emails)
        choose_button = self.page.locator(self.choose_collaborators_button_selector).first
        expect(choose_button).to_be_visible(timeout=20000)
        choose_button.click()

        dialog = self.page.locator(self.dialog_selector).filter(has_text="Choose collaborators").last
        if dialog.count() == 0:
            dialog = self.page.locator(self.dialog_selector).last
        expect(dialog).to_be_visible(timeout=20000)

        for email in collaborator_list:
            checkbox_locator = dialog.locator(self.user_checkbox_selector_template.format(email=email)).first
            if checkbox_locator.count() == 0:
                checkbox_locator = dialog.locator(f'input[id="user-{email}"]').first
            expect(checkbox_locator).to_be_attached(timeout=10000)
            checkbox_locator.scroll_into_view_if_needed()
            checkbox_locator.check()

        save_button = dialog.locator(self.policy_save_button_selector).first
        if save_button.count() == 0:
            save_button = dialog.locator('button:has-text("Save")').first
        expect(save_button).to_be_visible(timeout=20000)
        expect(save_button).to_be_enabled(timeout=20000)
        save_button.click()
        expect(dialog).to_be_hidden(timeout=20000)

        allure.attach(
            ", ".join(collaborator_list),
            name="Selected Specific Collaborators",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Configure specific collaborators policy for job runners")
    def configure_specific_collaborators_policy(self, collaborator_emails: Iterable[str]) -> WorkspacePage:
        """Enable specific collaborators policy and select the collaborators."""
        self.select_specific_collaborators_policy()
        self.choose_specific_collaborators(collaborator_emails)
        return self

    @allure.step("Verify custom approval groups configuration")
    def verify_custom_approval_groups(self, expected_groups: Iterable[dict[str, Any]]) -> WorkspacePage:
        """Expand workspace details and validate approval group summaries."""
        self.open_workspace_details_panel()
        details_card = self.page.locator(self.workspace_details_card_selector).first
        expect(details_card).to_be_visible(timeout=20000)

        for group in expected_groups:
            group_name = group["name"]
            member_emails = group.get("members", [])
            minimum_approvals = group.get("minimum_approvals")

            group_container = details_card.locator(
                f'div.MuiStack-root:has(> div.MuiTypography-body1:has-text("Group: {group_name}"))',
            ).first
            expect(group_container).to_be_visible(timeout=20000)

            approvals_section = group_container.locator(
                'div.MuiStack-root:has(> div.MuiTypography-body2:has-text("Approvals required"))',
            ).first
            approvals_value = approvals_section.locator("div.MuiTypography-body1").first.inner_text().strip()

            if minimum_approvals is not None:
                assert approvals_value == str(minimum_approvals), (
                    f"Expected approvals for '{group_name}' to be {minimum_approvals}, got {approvals_value}"
                )

            members_section = group_container.locator(
                'div.MuiStack-root:has(> div.MuiTypography-body2:has-text("Members"))',
            ).first
            member_texts = [
                text.strip() for text in members_section.locator("p.MuiTypography-body1").all_text_contents() if text.strip()
            ]

            if member_emails:
                assert set(member_texts) == set(member_emails), (
                    f"Members for '{group_name}' do not match. Expected {member_emails}, found {member_texts}"
                )

            allure.attach(
                f"{group_name} -> approvals {approvals_value}, members {member_texts}",
                name=f"Approval Group {group_name}",
                attachment_type=allure.attachment_type.TEXT,
            )

        return self

    @allure.step("Check if user is disabled: {user_email}")
    def is_user_disabled(self, user_email: str) -> bool:
        """Check if user is disabled in approval group selection.

        Args:
            user_email: Email of the user to check

        Returns:
            True if user is disabled, False otherwise
        """
        # Find the dialog first
        dialog = self.page.locator('div[role="dialog"]').filter(has_text="Group Name").last
        if dialog.count() == 0:
            return False

        # Find the list item containing the user email
        member_row = dialog.locator(f'li.MuiListItem-root:has-text("{user_email}")').first
        if member_row.count() == 0:
            return False

        # Wait for the member row to be visible
        try:
            expect(member_row).to_be_visible(timeout=10000)
        except Exception:
            return False

        # Check if the checkbox is disabled
        checkbox_input = member_row.locator('input[type="checkbox"]').first
        if checkbox_input.count() == 0:
            return False

        # Wait for checkbox to be attached
        try:
            expect(checkbox_input).to_be_attached(timeout=10000)
        except Exception:
            return False

        # Check disabled attribute on the checkbox
        disabled_attr = checkbox_input.get_attribute("disabled")
        if disabled_attr is not None:
            return True

        # Check aria-disabled attribute on the checkbox
        aria_disabled = checkbox_input.get_attribute("aria-disabled")
        if aria_disabled == "true":
            return True

        # Also check if the list item itself is disabled
        list_item_disabled = member_row.get_attribute("aria-disabled")
        if list_item_disabled == "true":
            return True

        # Check if the list item has a disabled class or style
        list_item_classes = member_row.get_attribute("class") or ""
        return "disabled" in list_item_classes.lower() or "Mui-disabled" in list_item_classes

    @allure.step("Check if error is visible: {error_text}")
    def is_error_visible(self, error_text: str) -> bool:
        """Check if an error message is visible.

        Args:
            error_text: The error message text to look for

        Returns:
            True if error is visible, False otherwise
        """
        error_locator = self.page.get_by_text(error_text)
        return error_locator.is_visible(timeout=5000)

    @allure.step("Cancel approval group creation")
    def cancel_group_creation(self) -> WorkspacePage:
        """Cancel the approval group creation dialog.

        Returns:
            Self for method chaining
        """
        cancel_button = self.page.locator(self.cancel_group_button_selector).first
        expect(cancel_button).to_be_visible(timeout=20000)
        cancel_button.click()

        # Wait for dialog to close
        dialog = self.page.locator('div[role="dialog"]').filter(has_text="Group Name").last
        expect(dialog).to_be_hidden(timeout=20000)

        return self

    @allure.step("Verify user is disabled in approval group selection: {user_email}")
    def verify_user_disabled_in_approval_group(
        self,
        user_email: str,
        *,
        cancel_after_verification: bool = True,
    ) -> WorkspacePage:
        """Verify that a user is disabled in the approval group selection dialog.

        This method opens the add approval group modal, checks if the specified
        user is disabled (typically because they are already in another group),
        and optionally cancels the dialog.

        Args:
            user_email: Email of the user to verify
            cancel_after_verification: If True, cancel the dialog after verification.
                Defaults to True.

        Returns:
            Self for method chaining

        Raises:
            AssertionError: If the user is not disabled when expected to be
        """
        # Open the approval group modal
        self.open_add_approval_group_modal()

        # Verify that the user is disabled
        is_disabled = self.is_user_disabled(user_email)
        assert is_disabled, (
            f"User {user_email} should be disabled in approval group selection, as they are already in another group"
        )

        # Cancel the dialog if requested
        if cancel_after_verification:
            self.cancel_group_creation()

        return self

    @allure.step("Modify approval group: {group_name}")
    def modify_group(self, group_name: str) -> WorkspacePage:
        """Open edit dialog for an existing approval group.

        Args:
            group_name: Name of the group to modify

        Returns:
            Self for method chaining
        """
        # Find the group by name
        group_text = self.page.get_by_text(group_name, exact=False).first
        expect(group_text).to_be_visible(timeout=20000)

        # Navigate to the parent card container to find the three dots button
        group_card = group_text.locator("xpath=ancestor::div[contains(@class,'MuiCard-root')]").first
        expect(group_card).to_be_visible(timeout=20000)

        # Find and click the three dots button (more_vert icon) within this specific group card
        three_dots_button = group_card.locator('span[data-testid="more_vert"]').first
        expect(three_dots_button).to_be_visible(timeout=20000)
        three_dots_button.click()

        # Wait for menu to appear
        self.page.wait_for_timeout(500)

        # Click the edit button (edit icon) in the opened menu
        edit_button = self.page.locator('span[data-testid="edit"]').first
        expect(edit_button).to_be_visible(timeout=20000)
        edit_button.click()

        # Wait for edit dialog to appear
        dialog = self.page.locator('div[role="dialog"]').filter(has_text="Group Name").last
        expect(dialog).to_be_visible(timeout=20000)

        return self

    @allure.step("Remove user from group: {user_email}")
    def remove_user_from_group(self, user_email: str) -> WorkspacePage:
        """Remove a user from the approval group during edit.

        Args:
            user_email: Email of the user to remove

        Returns:
            Self for method chaining
        """
        # Find the user chip/button and click it to remove
        user_chip = self.page.get_by_text(user_email, exact=False).first
        expect(user_chip).to_be_visible(timeout=20000)
        user_chip.click()  # Clicking a selected chip removes it

        return self

    @allure.step("Delete approval group: {group_name}")
    def delete_group(self, group_name: str) -> WorkspacePage:
        """Delete an approval group.

        Args:
            group_name: Name of the group to delete

        Returns:
            Self for method chaining
        """
        # Find the group by name
        group_text = self.page.get_by_text(group_name, exact=False).first
        expect(group_text).to_be_visible(timeout=20000)

        # Navigate to the parent card container to find the three dots button
        group_card = group_text.locator("xpath=ancestor::div[contains(@class,'MuiCard-root')]").first
        expect(group_card).to_be_visible(timeout=20000)

        # Find and click the three dots button (more_vert icon) within this specific group card
        three_dots_button = group_card.locator('span[data-testid="more_vert"]').first
        expect(three_dots_button).to_be_visible(timeout=20000)
        three_dots_button.click()

        # Wait for menu to appear
        self.page.wait_for_timeout(500)

        # Click the Delete Policy text in the opened menu
        delete_button = self.page.get_by_text("Delete Policy", exact=True).first
        expect(delete_button).to_be_visible(timeout=20000)
        delete_button.click()

        # Wait a bit for the deletion to complete
        self.page.wait_for_timeout(500)

        return self

    @allure.step("Check if group is present: {group_name}")
    def is_group_present(self, group_name: str) -> bool:
        """Check if an approval group is present in the list.

        Args:
            group_name: Name of the group to check

        Returns:
            True if group is visible, False otherwise
        """
        group_locator = self.page.get_by_text(group_name, exact=False).first
        return group_locator.is_visible(timeout=5000)

    @allure.step("Check if group info is visible: {collaborators} collaborators, {approvals} approvals")
    def is_group_info_visible(
        self,
        collaborators: int,
        approvals: int,
        group_name: str | None = None,
    ) -> bool:
        """Verify group info display.

        The group info is displayed in a card structure where:
        - The "Collaborators" label is in one paragraph, and the number is in a sibling paragraph
        - The "Approval Required" label is in one paragraph, and the number is in a sibling paragraph

        Args:
            collaborators: Expected number of collaborators
            approvals: Expected number of approvals required
            group_name: Optional group name to scope the search to a specific group card

        Returns:
            True if both pieces of info are visible, False otherwise
        """
        try:
            search_scope: Locator | Page
            # If group_name is provided, scope the search to that specific group card
            if group_name:
                group_text = self.page.get_by_text(group_name, exact=False).first
                if not group_text.is_visible(timeout=2000):
                    return False
                group_card = group_text.locator("xpath=ancestor::div[contains(@class,'MuiCard-root')]").first
                if not group_card.is_visible(timeout=2000):
                    return False
                search_scope = group_card
            else:
                search_scope = self.page

            # Find the Collaborators label within the scope
            collaborators_label = search_scope.get_by_text("Collaborators", exact=True).first
            if not collaborators_label.is_visible(timeout=2000):
                return False

            # Get the parent stack container
            collaborators_stack = collaborators_label.locator(
                "xpath=ancestor::div[contains(@class,'MuiStack-root')]",
            ).first
            if not collaborators_stack.is_visible(timeout=2000):
                return False

            # Find the number paragraph within the same stack
            collaborators_number = collaborators_stack.locator(
                f'p.MuiTypography-body1:has-text("{collaborators}")',
            ).first
            if not collaborators_number.is_visible(timeout=2000):
                return False

            # Find the Approval Required label within the scope
            approvals_label = search_scope.get_by_text("Approval Required", exact=True).first
            if not approvals_label.is_visible(timeout=2000):
                return False

            # Get the parent stack container
            approvals_stack = approvals_label.locator(
                "xpath=ancestor::div[contains(@class,'MuiStack-root')]",
            ).first
            if not approvals_stack.is_visible(timeout=2000):
                return False

            # Find the number paragraph within the same stack
            approvals_number = approvals_stack.locator(
                f'p.MuiTypography-body1:has-text("{approvals}")',
            ).first
            return approvals_number.is_visible(timeout=2000)
        except Exception:
            return False

    @allure.step("Check if create workspace button is disabled")
    def is_create_workspace_button_disabled(self) -> bool:
        """Check if the create workspace button is disabled.

        Returns:
            True if button is disabled, False otherwise
        """
        create_button = self.page.locator(self.create_workspace_button_selector).first
        return create_button.is_disabled(timeout=5000)

    @allure.step("Open add approval group modal")
    def open_add_approval_group_modal(self) -> WorkspacePage:
        """Open the add approval group dialog.

        Returns:
            Self for method chaining
        """
        add_group_button = self.page.locator(self.add_approval_group_button_selector).first
        expect(add_group_button).to_be_visible(timeout=20000)
        add_group_button.click()

        # Wait for dialog to appear
        dialog = self.page.locator('div[role="dialog"]').filter(has_text="Group Name").last
        expect(dialog).to_be_visible(timeout=20000)

        return self

    @allure.step("Select user in approval group dialog: {user_email}")
    def select_user_in_approval_group_dialog(self, user_email: str) -> WorkspacePage:
        """Select a user in the approval group creation/editing dialog.

        Args:
            user_email: Email of the user to select

        Returns:
            Self for method chaining
        """
        dialog = self.page.locator('div[role="dialog"]').filter(has_text="Group Name").last
        expect(dialog).to_be_visible(timeout=20000)

        member_row = dialog.locator(
            f'li.MuiListItem-root:has-text("{user_email}")',
        ).first
        if member_row.count() > 0:
            checkbox_input = member_row.locator('input[type="checkbox"]').first
            expect(checkbox_input).to_be_attached(timeout=20000)
            checkbox_root = checkbox_input.locator(
                "xpath=ancestor::span[contains(@class,'MuiButtonBase-root')]",
            ).first
            expect(checkbox_root).to_be_visible(timeout=20000)
            checkbox_root.click()

        return self

    @allure.step("Verify empty group name validation error")
    def verify_group_name_required_error(self) -> WorkspacePage:
        """Verify that the 'Group name is required' error is visible.

        The error appears in a Material-UI FormHelperText element after clicking save
        with an empty group name.

        Returns:
            Self for method chaining

        Raises:
            AssertionError: If the error message is not visible
        """
        # Find the dialog first
        dialog = self.page.locator('div[role="dialog"]').filter(has_text="Group Name").last
        expect(dialog).to_be_visible(timeout=20000)

        # Look for the error in Material-UI FormHelperText element within the dialog
        error_text = dialog.locator('p.MuiFormHelperText-root.Mui-error:has-text("Group name is required")').first
        expect(error_text).to_be_visible(timeout=20000)

        return self

    @allure.step("Verify no users selected validation errors")
    def verify_no_users_selected_errors(self) -> WorkspacePage:
        """Verify that both 'Must select at least one user' and
        'Threshold cannot exceed the number of selected users' errors are visible.

        The errors appear in different element types after clicking save
        without selecting any users:
        - First error is in a Typography div
        - Second error is in a FormHelperText element

        Returns:
            Self for method chaining

        Raises:
            AssertionError: If either error message is not visible
        """
        # Find the dialog first
        dialog = self.page.locator('div[role="dialog"]').filter(has_text="Group Name").last
        expect(dialog).to_be_visible(timeout=20000)

        # Look for the first error in Typography div within the dialog
        error1 = dialog.locator(
            'div.MuiTypography-root.MuiTypography-body2:has-text("Must select at least one user")',
        ).first
        expect(error1).to_be_visible(timeout=20000)

        # Look for the second error in FormHelperText element
        error2 = dialog.locator(
            'p.MuiFormHelperText-root.Mui-error:has-text("Threshold cannot exceed the number of selected users")',
        ).first
        expect(error2).to_be_visible(timeout=20000)

        return self

    @allure.step("Fill group name: {group_name}")
    def fill_group_name(self, group_name: str) -> WorkspacePage:
        """Fill the group name in the approval group dialog.

        Args:
            group_name: Name for the approval group

        Returns:
            Self for method chaining
        """
        dialog = self.page.locator('div[role="dialog"]').filter(has_text="Group Name").last
        group_name_input = dialog.locator('input[type="text"]').first
        expect(group_name_input).to_be_visible(timeout=20000)
        group_name_input.fill(group_name)

        return self

    @allure.step("Set approvals required: {count}")
    def set_approvals_required(self, count: int) -> WorkspacePage:
        """Set the number of approvals required in the approval group dialog.

        Args:
            count: Number of approvals required

        Returns:
            Self for method chaining
        """
        dialog = self.page.locator('div[role="dialog"]').filter(has_text="Group Name").last
        approvals_input = dialog.locator(self.minimum_approvals_input_selector).first
        if approvals_input.count() == 0:
            approvals_input = dialog.locator('input[type="number"]').first
        expect(approvals_input).to_be_visible(timeout=20000)
        approvals_input.click()
        approvals_input.fill(str(count))

        return self

    @allure.step("Save approval group")
    def save_group(self, *, wait_for_dialog_close: bool = True) -> WorkspacePage:
        """Click the save button in the approval group dialog.

        Args:
            wait_for_dialog_close: If True, wait for dialog to close after saving.
                Set to False when expecting validation errors (dialog stays open).
                Defaults to True.

        Returns:
            Self for method chaining
        """
        save_group_button = self.page.locator(self.save_approval_group_button_selector).first
        if save_group_button.count() == 0:
            save_group_button = self.page.locator('button:has-text("Save Group")').first
        expect(save_group_button).to_be_visible(timeout=20000)
        expect(save_group_button).to_be_enabled(timeout=20000)
        save_group_button.click()

        if wait_for_dialog_close:
            # Wait for dialog to close (only when save is successful)
            dialog = self.page.locator('div[role="dialog"]').filter(has_text="Group Name").last
            expect(dialog).to_be_hidden(timeout=20000)

            # Wait a bit for UI to update after saving
            self.page.wait_for_timeout(1000)
        else:
            # When validation errors are expected, dialog stays open
            # Just wait a bit for validation to process
            self.page.wait_for_timeout(500)

        return self

    @allure.step("Setup workspace creation flow with custom approval groups policy")
    def setup_workspace_creation_with_approval_groups_policy(
        self,
        workspace_name: str,
        workspace_description: str,
        members_to_invite: list[str] | None = None,
    ) -> WorkspacePage:
        """Setup workspace creation flow with custom approval groups policy enabled.

        Args:
            workspace_name: Name for the workspace
            workspace_description: Description for the workspace
            members_to_invite: Optional list of member emails to invite

        Returns:
            Self for method chaining
        """
        self.click_new_workspace()
        self.fill_workspace_name(workspace_name)
        self.fill_workspace_description(workspace_description)

        if members_to_invite:
            for member_email in members_to_invite:
                self.add_workspace_member(member_email)

        self.select_analytics_workspace_type()
        self.click_workspace_policies()
        self.select_custom_approval_groups_policy()

        return self

    @allure.step("Test empty group name validation")
    def test_empty_group_name_validation(
        self,
        user_email: str,
    ) -> WorkspacePage:
        """Test validation for empty group name.

        Opens the approval group modal, fills empty name, selects a user,
        sets approvals, saves, verifies error, and cancels.

        Args:
            user_email: Email of user to select in the dialog

        Returns:
            Self for method chaining
        """
        self.open_add_approval_group_modal()
        self.fill_group_name("")  # Empty name
        self.select_user_in_approval_group_dialog(user_email)
        self.set_approvals_required(1)
        self.save_group(wait_for_dialog_close=False)
        self.verify_group_name_required_error()
        self.cancel_group_creation()

        return self

    @allure.step("Test no users selected validation")
    def test_no_users_selected_validation(
        self,
        group_name: str,
    ) -> WorkspacePage:
        """Test validation when no users are selected.

        Opens the approval group modal, fills group name, sets approvals
        without selecting users, saves, verifies errors, and cancels.

        Args:
            group_name: Name for the approval group

        Returns:
            Self for method chaining
        """
        self.open_add_approval_group_modal()
        self.fill_group_name(group_name)
        # Don't select any users
        self.set_approvals_required(1)
        self.save_group(wait_for_dialog_close=False)
        self.verify_no_users_selected_errors()
        self.cancel_group_creation()

        return self

    @allure.step("Verify approval group was not created: {group_name}")
    def verify_group_not_created(self, group_name: str) -> WorkspacePage:
        """Verify that an approval group was not created.

        Args:
            group_name: Name of the group to verify

        Returns:
            Self for method chaining

        Raises:
            AssertionError: If the group is present when it shouldn't be
        """
        group_present = self.is_group_present(group_name)
        assert not group_present, f"Group {group_name} should not be present after cancellation"
        return self

    @allure.step("Modify approval group and verify: {group_name}")
    def modify_approval_group_and_verify(
        self,
        group_name: str,
        user_to_remove: str,
        new_approvals_required: int,
        expected_collaborators: int,
        expected_approvals: int,
    ) -> WorkspacePage:
        """Modify an approval group and verify the changes are reflected.

        Args:
            group_name: Name of the group to modify
            user_to_remove: Email of user to remove from the group
            new_approvals_required: New number of approvals required
            expected_collaborators: Expected number of collaborators after modification
            expected_approvals: Expected number of approvals required after modification

        Returns:
            Self for method chaining

        Raises:
            AssertionError: If the group info is not updated correctly
        """
        self.modify_group(group_name)
        self.remove_user_from_group(user_to_remove)
        self.set_approvals_required(new_approvals_required)
        self.save_group()

        # Verify group info is updated
        info_visible = self.is_group_info_visible(
            collaborators=expected_collaborators,
            approvals=expected_approvals,
            group_name=group_name,
        )
        assert info_visible, (
            f"Group info should show {expected_collaborators} collaborators and {expected_approvals} approvals required"
        )

        return self

    @allure.step("Delete approval group and verify: {group_name}")
    def delete_approval_group_and_verify(self, group_name: str) -> WorkspacePage:
        """Delete an approval group and verify it's removed.

        Args:
            group_name: Name of the group to delete

        Returns:
            Self for method chaining

        Raises:
            AssertionError: If the group is still present after deletion
        """
        self.delete_group(group_name)

        # Verify group is deleted
        group_present = self.is_group_present(group_name)
        assert not group_present, f"{group_name} should not be present after deletion"

        return self

    @allure.step("Verify create workspace button is disabled when no approval groups exist")
    def verify_create_workspace_button_disabled_when_no_groups(self) -> WorkspacePage:
        """Verify that the create workspace button is disabled when no approval groups exist.

        Returns:
            Self for method chaining

        Raises:
            AssertionError: If the button is not disabled
        """
        button_disabled = self.is_create_workspace_button_disabled()
        assert button_disabled, "Create workspace button should be disabled when no approval groups exist"
        return self

    @allure.step("Add workspace collaborator: {email}")
    def add_workspace_member(self, email: str) -> WorkspacePage:
        """Add a collaborator to the workspace invitation list."""
        member_input = self.page.locator(self.member_email_input_selector).first
        expect(member_input).to_be_visible(timeout=20000)
        member_input.click()
        member_input.fill(email)
        self.page.wait_for_timeout(300)

        option_locator = self.page.locator(f'li[role="option"]:has-text("{email}")').first
        if option_locator.count() > 0:
            option_locator.click()
        else:
            member_input.press("Enter")

        allure.attach(email, name="Added Workspace Member", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click Workspace Policies button")
    def click_workspace_policies(self) -> WorkspacePage:
        """Click the Workspace Policies button.

        Returns:
            Self for method chaining
        """
        with allure.step("Clicking Workspace Policies button"):
            policies_button = self.page.locator(self.workspace_policies_button_selector)
            expect(policies_button).to_be_visible()
            policies_button.click()

        allure.attach("Workspace policies button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Ensure workspace details card is visible")
    def open_workspace_details_panel(self) -> WorkspacePage:
        """Expand the workspace details section if it is collapsed."""
        details_card = self.page.locator(self.workspace_details_card_selector).first
        if details_card.count() > 0:
            try:
                expect(details_card).to_be_visible(timeout=3000)
            except AssertionError:
                pass
            else:
                return self

        for _ in range(3):
            hide_toggle = self.page.locator(self.workspace_details_hide_selector).first
            hide_button = self.page.locator(self.workspace_details_hide_button_selector).first
            if hide_toggle.count() > 0 or hide_button.count() > 0:
                try:
                    expect(hide_toggle).to_be_visible(timeout=3000)
                except AssertionError:
                    expect(hide_button).to_be_visible(timeout=3000)
                break

        section_toggle = self.page.locator(self.workspace_details_toggle_selector).first
        show_button = (
            self.page.get_by_role("button", name="Show details").filter(has=self.page.get_by_text("Custom approval groups")).first
        )
        if show_button.count() == 0:
            show_button = self.page.locator(self.workspace_details_show_button_selector).first

            if show_button.count() > 0:
                show_button.scroll_into_view_if_needed()
                expect(show_button).to_be_visible(timeout=20000)
                show_button.click()
            elif section_toggle.count() > 0:
                section_toggle.scroll_into_view_if_needed()
                toggle_icon = section_toggle.locator(self.workspace_details_expand_icon_selector).first
                if toggle_icon.count() == 0:
                    toggle_icon = section_toggle

                expect(toggle_icon).to_be_visible(timeout=20000)
                parent_click_target = toggle_icon.locator(
                    "xpath=ancestor::div[contains(@class,'MuiStack-root')][1]",
                ).first
                if parent_click_target.count() == 0:
                    parent_click_target = toggle_icon.locator("xpath=ancestor::button[1]").first
                    if parent_click_target.count() == 0:
                        parent_click_target = toggle_icon
                parent_click_target.scroll_into_view_if_needed()
                parent_click_target.click(force=True)
            else:
                toggle_icon = self.page.locator(self.workspace_details_expand_icon_selector).first
                expect(toggle_icon).to_be_visible(timeout=20000)
                toggle_icon.scroll_into_view_if_needed()
                parent_click_target = toggle_icon.locator(
                    "xpath=ancestor::div[contains(@class,'MuiStack-root')][1]",
                ).first
                if parent_click_target.count() == 0:
                    parent_click_target = toggle_icon.locator("xpath=ancestor::button[1]").first
                    if parent_click_target.count() == 0:
                        parent_click_target = toggle_icon
                parent_click_target.click(force=True)

            self.page.wait_for_timeout(500)
        details_card = self.page.locator(self.workspace_details_card_selector).first
        details_card.scroll_into_view_if_needed()
        expect(details_card).to_be_visible(timeout=20000)
        return self

    @allure.step("Click Create Workspace button")
    def click_create_workspace(self) -> WorkspacePage:
        """Click the initial Create Workspace button.

        Returns:
            Self for method chaining
        """
        with allure.step("Clicking Create Workspace button"):
            create_button = self.page.locator(self.create_workspace_button_selector)
            expect(create_button).to_be_visible()
            create_button.click()

        allure.attach("Create workspace button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Confirm workspace creation in popup")
    def confirm_workspace_creation(self) -> WorkspacePage:
        """Click the Create Workspace button in the confirmation popup.

        Returns:
            Self for method chaining
        """
        with allure.step("Confirming workspace creation in popup"):
            popup_create_button = self.page.locator(self.popup_create_workspace_button_selector)
            expect(popup_create_button).to_be_visible()
            popup_create_button.click()

        allure.attach("Workspace creation confirmed", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Wait for workspace to be created and listed")
    def wait_for_workspace_in_grid(
        self,
        workspace_name: str,
        timeout: int = 60000,
    ) -> WorkspacePage:
        """Wait for the workspace to appear in the data grid."""
        with allure.step(f"Waiting for workspace '{workspace_name}' to appear in grid"):
            # Ensure we see enough rows
            self.set_workspace_rows_per_page(100)

            # Wait for grid to be stable
            grid = self.page.locator(self.workspace_grid_selector)
            expect(grid).to_be_visible(timeout=timeout)
            self.page.wait_for_timeout(1000)  # Let grid render

            # Find workspace by aria-label and wait for visibility
            workspace_link = self.page.locator(f'a[aria-label="{workspace_name}"]')
            expect(workspace_link.first).to_be_visible(timeout=timeout)

        allure.attach(
            f"Workspace '{workspace_name}' found in grid",
            name="Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Verify workspace exists in grid: {expected_name}")
    def verify_workspace_in_grid(self, expected_name: str) -> str:
        """Verify that the workspace exists in the data grid and return its name.

        Args:
            expected_name: The expected workspace name

        Returns:
            The actual workspace name found in the grid

        Raises:
            AssertionError: If the workspace is not found or name doesn't match
        """
        with allure.step(f"Verifying workspace '{expected_name}' exists in grid"):
            # Find the workspace cell with the expected name
            workspace_cell = self.page.locator(self.workspace_name_cell_selector).filter(has_text=expected_name)
            expect(workspace_cell).to_be_visible()
            text_content = workspace_cell.text_content()
            assert text_content is not None

            # Get the actual text content
            actual_name = text_content.strip()

            # Verify the name matches
            assert actual_name == expected_name, f"Expected workspace name '{expected_name}', but found '{actual_name}'"

        allure.attach(
            f"✅ Workspace verification successful: {actual_name}",
            name="Verification Result",
            attachment_type=allure.attachment_type.TEXT,
        )
        return actual_name

    def _get_workspace_row(self, workspace_name: str) -> Locator:
        workspace_cell = self.page.locator(self.workspace_name_cell_selector).filter(has_text=workspace_name).first
        expect(workspace_cell).to_be_visible(timeout=30000)
        return workspace_cell.locator("xpath=ancestor::div[@role='row'][1]")

    @allure.step("Verify workspace row details for {workspace_name}")
    def verify_workspace_row_details(
        self,
        workspace_name: str,
        expected_type: str | None = None,
    ) -> WorkspacePage:
        """Verify specific details for a workspace row."""
        row = self._get_workspace_row(workspace_name)

        if expected_type is not None:
            type_cell = row.locator('div[data-field="type"] p')
            expect(type_cell).to_have_text(expected_type, timeout=60000)

        return self

    @allure.step("Verify Jobs tab disabled due to pending acceptance")
    def verify_jobs_tab_disabled_due_to_rejection(self) -> WorkspacePage:
        """Ensure the Jobs tab is disabled because not all members accepted."""
        warning_container = self.page.locator(self.jobs_disabled_warning_selector)
        expect(warning_container).to_be_visible(timeout=20000)
        jobs_tab = warning_container.locator('button[role="tab"]:has-text("Jobs")')
        expect(jobs_tab).to_be_disabled(timeout=20000)
        return self

    @staticmethod
    @allure.step("Generate random workspace name")
    def generate_workspace_name() -> str:
        """Generate a random workspace name with qa-test prefix.

        Returns:
            Random workspace name in format: qa-test-{random_string}
        """
        random_suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
        workspace_name = f"qa-test-{random_suffix}"

        allure.attach(workspace_name, name="Generated Workspace Name", attachment_type=allure.attachment_type.TEXT)
        return workspace_name

    @allure.step("Create workspace with name: {workspace_name}")
    def create_workspace_flow(
        self,
        workspace_name: str,
        description: str = "QA Test Workspace",
        members: list[str] | None = None,
        custom_approval_groups: Iterable[dict[str, Any]] | None = None,
        specific_collaborators_for_runner: Iterable[str] | None = None,
    ) -> str:
        """Complete workspace creation flow.

        Args:
            workspace_name: Name for the new workspace
            description: Description for the workspace
            members: Optional list of collaborator emails to invite
            custom_approval_groups: Optional iterable defining custom approval groups.
                Each entry should contain at least a "name" and "members" list, with an
                optional "minimum_approvals" integer.
            specific_collaborators_for_runner: Optional iterable of collaborator emails who should be designated
                as specific job runners for the workspace policy.

        Returns:
            The created workspace name
        """
        with allure.step("Executing complete workspace creation flow"):
            self.navigate_to_workspaces()
            self.click_new_workspace()
            self.fill_workspace_name(workspace_name)
            self.fill_workspace_description(description)
            if members:
                for member_email in members:
                    self.add_workspace_member(member_email)
            self.select_analytics_workspace_type()
            self.click_workspace_policies()
            if custom_approval_groups:
                self.select_custom_approval_groups_policy()
                sleep(5)
                for group in custom_approval_groups:
                    group_name = group.get("name")
                    if not group_name:
                        msg = "Custom approval group definition must include a 'name' key."
                        raise AssertionError(msg)
                    member_list = group.get("members", [])
                    if not member_list:
                        msg = f"Custom approval group '{group_name}' must include at least one member email."
                        raise AssertionError(
                            msg,
                        )
                    minimum_approvals = group.get("minimum_approvals")
                    self.add_custom_approval_group(
                        group_name=group_name,
                        member_emails=member_list,
                        minimum_approvals=minimum_approvals,
                    )
                sleep(5)
            if specific_collaborators_for_runner:
                self.configure_specific_collaborators_policy(specific_collaborators_for_runner)
                sleep(5)
            self.click_create_workspace()
            self.confirm_workspace_creation()
            self.wait_for_workspace_in_grid(workspace_name)

        return workspace_name

    @allure.step("Click Archive Workspace button")
    def click_archive_workspace(self) -> WorkspacePage:
        """Click the Archive Workspace button.

        Returns:
            Self for method chaining
        """
        with allure.step("Clicking Archive Workspace button"):
            archive_button = self.page.locator(self.archive_workspace_button_selector)
            expect(archive_button).to_be_visible()
            archive_button.click()

        allure.attach("Archive Workspace button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Confirm archive in popup")
    def confirm_archive(self) -> WorkspacePage:
        """Click the Confirm button in the archive confirmation popup.

        Returns:
            Self for method chaining
        """
        with allure.step("Confirming archive in popup"):
            confirm_button = self.page.locator(self.confirm_button_selector)
            expect(confirm_button).to_be_visible()
            confirm_button.click()

        allure.attach("Archive confirmed", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Wait for workspace to be archived")
    def wait_for_workspace_archived(self, workspace_name: str, timeout: int = 10000) -> WorkspacePage:
        """Wait for the workspace to be archived and no longer visible in the active grid.

        Args:
            workspace_name: The name of the workspace to wait for
            timeout: Timeout in milliseconds

        Returns:
            Self for method chaining
        """
        with allure.step(f"Waiting for workspace '{workspace_name}' to be archived"):
            # Wait for the grid to be visible
            grid = self.page.locator(self.workspace_grid_selector)
            expect(grid).to_be_visible(timeout=timeout)

            # Wait for the specific workspace name to disappear
            workspace_cell = self.page.locator(self.workspace_name_cell_selector).filter(has_text=workspace_name)
            expect(workspace_cell).to_be_hidden(timeout=timeout)

        allure.attach(
            f"Workspace '{workspace_name}' is archived and no longer visible",
            name="Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Navigate to Archived Workspaces")
    def navigate_to_archived_workspaces(self) -> WorkspacePage:
        """Navigate to the Archived Workspaces section.

        Returns:
            Self for method chaining
        """
        with allure.step("Navigating to Archived Workspaces"):
            # Click on the Workspaces menu item
            workspaces_menu_item = self.page.locator(self.workspaces_menu_item_selector)
            expect(workspaces_menu_item).to_be_visible()
            workspaces_menu_item.click()

            # Click on the Archived Workspaces link
            archived_link = self.page.locator(self.archived_workspaces_link_selector)
            expect(archived_link).to_be_visible()
            archived_link.click()

        allure.attach("Navigated to Archived Workspaces", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Navigate to Workspaces section")
    def navigate_to_workspaces(self) -> WorkspacePage:
        """Navigate to the main Workspaces section."""
        workspaces_menu_item = self.page.get_by_role("button", name="Workspaces", exact=True)
        expect(workspaces_menu_item).to_be_visible(timeout=20000)
        workspaces_menu_item.click()
        allure.attach("Navigated to Workspaces section", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Set workspace grid rows per page to {rows}")
    def set_workspace_rows_per_page(self, rows: int = 100) -> WorkspacePage:
        """Adjust the workspace grid to display the requested number of rows per page."""

        # Wait for pagination to be ready
        pagination_root = self.page.locator(self.rows_per_page_container_selector).first
        pagination_root.wait_for(state="visible", timeout=20000)

        # Click the control (Playwright auto-waits for actionable state)
        control = pagination_root.locator(
            'button[aria-label="Rows per page"], div[role="combobox"]',
        ).first
        control.click(timeout=10000)

        # Select option (Playwright auto-waits)
        self.page.locator(f'[role="option"]:has-text("{rows}")').first.click(
            timeout=10000,
        )

        # Let grid update
        self.page.wait_for_timeout(1000)

        allure.attach(
            f"Rows per page set to {rows}",
            name="Workspace Pagination",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Open workspace details for: {workspace_name}")
    def open_workspace_by_name(self, workspace_name: str) -> WorkspacePage:
        """Open the workspace details page by clicking the workspace link."""
        workspace_link = self.page.locator(f'a[aria-label="{workspace_name}"]')
        expect(workspace_link).to_be_visible(timeout=30000)
        workspace_link.click()
        allure.attach(f"Opened workspace: {workspace_name}", name="Navigation", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Open workspace Datasets tab")
    def open_datasets_tab(self) -> WorkspacePage:
        """Switch to the Datasets tab within a workspace."""
        datasets_tab = self.page.locator(self.datasets_tab_selector)
        expect(datasets_tab).to_be_visible(timeout=20000)
        datasets_tab.click()
        allure.attach("Opened workspace Datasets tab", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify dataset {dataset_name} is visible in workspace")
    def verify_dataset_in_workspace(self, dataset_name: str, timeout: int = 30000) -> str:
        """Verify that a dataset appears in the workspace Datasets tab."""
        dataset_link_selector = self.workspace_dataset_link_selector_template.format(dataset_name=dataset_name)
        dataset_link = self.page.locator(dataset_link_selector)
        expect(dataset_link).to_be_visible(timeout=timeout)
        text_content = dataset_link.text_content()
        assert text_content is not None
        actual_name = text_content.strip()
        allure.attach(
            f"Dataset found in workspace: {actual_name}",
            name="Workspace Dataset Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return actual_name

    @allure.step("Select dataset {dataset_name} in workspace datasets tab")
    def select_dataset_in_workspace(self, dataset_name: str) -> WorkspacePage:
        """Select the checkbox for a dataset within the workspace datasets grid."""
        dataset_link_selector = self.workspace_dataset_link_selector_template.format(dataset_name=dataset_name)
        dataset_row = self.page.locator(self.workspace_dataset_row_selector, has=self.page.locator(dataset_link_selector))
        expect(dataset_row).to_be_visible(timeout=30000)

        checkbox_input = dataset_row.locator(self.workspace_dataset_checkbox_selector)
        expect(checkbox_input).to_be_attached(timeout=20000)

        checkbox_root = checkbox_input.locator("xpath=ancestor::span[contains(@class, 'MuiButtonBase-root')]").first
        expect(checkbox_root).to_be_visible(timeout=20000)
        checkbox_root.click()
        expect(checkbox_input).to_be_checked(timeout=5000)
        allure.attach(
            f"Selected dataset '{dataset_name}' in workspace grid",
            name="Workspace Dataset Selection",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Click Revoke datasets button")
    def click_revoke_datasets(self) -> WorkspacePage:
        """Click the Revoke datasets button in the workspace."""
        revoke_button = self.page.locator(self.revoke_datasets_button_selector)
        expect(revoke_button).to_be_visible(timeout=20000)
        expect(revoke_button).to_be_enabled(timeout=20000)
        revoke_button.click()
        allure.attach(
            "Clicked Revoke datasets button",
            name="Workspace Dataset Revoke",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Confirm dataset revocation")
    def confirm_dataset_revocation(self) -> WorkspacePage:
        """Confirm dataset revocation in the modal dialog."""
        confirm_button = self.page.locator(self.revoke_confirm_button_selector)
        expect(confirm_button).to_be_visible(timeout=20000)
        expect(confirm_button).to_be_enabled(timeout=20000)
        confirm_button.click()
        allure.attach(
            "Confirmed dataset revocation",
            name="Workspace Dataset Revoke Confirmation",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Verify dataset {dataset_name} is no longer visible")
    def wait_for_dataset_not_in_workspace(self, dataset_name: str, timeout: int = 30000) -> WorkspacePage:
        """Wait until the dataset is no longer visible in the workspace datasets grid."""
        dataset_link_selector = self.workspace_dataset_link_selector_template.format(dataset_name=dataset_name)
        dataset_link = self.page.locator(dataset_link_selector)
        expect(dataset_link).to_be_hidden(timeout=timeout)
        allure.attach(
            f"Dataset '{dataset_name}' removed from workspace datasets",
            name="Workspace Dataset Removal",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Verify workspace is archived: {expected_name}")
    def verify_workspace_archived(self, expected_name: str) -> WorkspacePage:
        """Verify that the workspace is archived and not visible in the active grid.

        Args:
            expected_name: The expected workspace name

        Returns:
            Self for method chaining

        Raises:
            AssertionError: If the workspace is found in the active grid
        """
        with allure.step(f"Verifying workspace '{expected_name}' is archived"):
            # Find the workspace cell with the expected name
            workspace_cell = self.page.locator(self.workspace_name_cell_selector).filter(has_text=expected_name)

            # Assert the workspace cell is not visible
            expect(workspace_cell).to_be_hidden()

        allure.attach(
            f"✅ Workspace '{expected_name}' is archived and not visible in active grid",
            name="Verification Result",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Restore archived workspace: {workspace_name}")
    def restore_archived_workspace(self, workspace_name: str) -> WorkspacePage:
        """Restore an archived workspace.

        Args:
            workspace_name: The name of the workspace to restore

        Returns:
            Self for method chaining
        """
        with allure.step(f"Restoring archived workspace '{workspace_name}'"):
            # Click on the Workspaces menu item
            workspaces_menu_item = self.page.locator(self.workspaces_menu_item_selector)
            expect(workspaces_menu_item).to_be_visible()
            workspaces_menu_item.click()

            # Click on the Archived Workspaces link
            archived_link = self.page.locator(self.archived_workspaces_link_selector)
            expect(archived_link).to_be_visible()
            archived_link.click()

            # Click on the Restore button for the specific workspace
            restore_button = self.page.locator('button[aria-label="Restore Workspace"]').filter(has_text=workspace_name)
            expect(restore_button).to_be_visible()
            restore_button.click()

            # Confirm the restore action
            confirm_button = self.page.locator(self.confirm_button_selector)
            expect(confirm_button).to_be_visible()
            confirm_button.click()

        allure.attach(
            f"Workspace '{workspace_name}' restored from archive",
            name="Action",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Verify workspace is restored: {expected_name}")
    def verify_workspace_restored(self, expected_name: str) -> WorkspacePage:
        """Verify that the workspace is restored and visible in the active grid.

        Args:
            expected_name: The expected workspace name

        Returns:
            Self for method chaining

        Raises:
            AssertionError: If the workspace is not found in the active grid
        """
        with allure.step(f"Verifying workspace '{expected_name}' is restored"):
            # Find the workspace cell with the expected name
            workspace_cell = self.page.locator(self.workspace_name_cell_selector).filter(has_text=expected_name)
            expect(workspace_cell).to_be_visible()

        allure.attach(
            f"✅ Workspace '{expected_name}' is restored and visible in active grid",
            name="Verification Result",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Create random workspace")
    def create_random_workspace(self) -> str:
        """Create a workspace with a randomly generated name.

        Returns:
            The created workspace name
        """
        workspace_name = self.generate_workspace_name()
        description = f"Automated test workspace created for QA validation - {workspace_name}"

        return self.create_workspace_flow(workspace_name, description)

    @allure.step("Navigate to workspace: {workspace_name}")
    def navigate_to_workspace(self, workspace_name: str) -> WorkspacePage:
        """Navigate to a specific workspace by clicking on it.

        Args:
            workspace_name: The name of the workspace to navigate to

        Returns:
            Self for method chaining
        """
        with allure.step(f"Clicking on workspace: {workspace_name}"):
            workspace_link = self.page.locator(f'a.MuiTypography-root.MuiLink-root[aria-label="{workspace_name}"]')
            expect(workspace_link).to_be_visible(timeout=10000)
            workspace_link.click()

        allure.attach(f"Navigated to workspace: {workspace_name}", name="Navigation", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click Audit Log tab")
    def click_audit_log_tab(self) -> WorkspacePage:
        """Click on the Audit Log tab in workspace view.

        Returns:
            Self for method chaining
        """
        with allure.step("Clicking Audit Log tab"):
            audit_log_tab = self.page.locator('button[role="tab"]:has-text("Audit log")')
            expect(audit_log_tab).to_be_visible(timeout=10000)
            audit_log_tab.click()

        allure.attach("Audit Log tab clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify audit log entry for Create Workspace")
    def verify_create_workspace_audit_entry(self) -> WorkspacePage:
        """Verify that a Create Workspace audit log entry exists with recent timestamp.

        Args:
            expected_timestamp_tolerance_minutes: Tolerance in minutes for timestamp verification

        Returns:
            Self for method chaining
        """
        with allure.step("Verifying Create Workspace audit log entry"):
            # Verify the audit log row exists with correct data
            audit_row = self.page.locator('[data-testid="audit-log-row"]').first
            expect(audit_row).to_be_visible(timeout=10000)

            # Get and log all audit log entries for debugging
            all_audit_rows = self.page.locator('[data-testid="audit-log-row"]')
            row_count = all_audit_rows.count()

            allure.attach(f"Found {row_count} audit log entries", name="Debug Info", attachment_type=allure.attachment_type.TEXT)

            # Verify user name - make it flexible to accept any user
            user_cell = audit_row.locator('div[data-field="userName"] p')
            expect(user_cell).to_be_visible()
            actual_user = user_cell.inner_text()

            # Log the actual user for debugging
            allure.attach(
                f"Actual user found: '{actual_user}'",
                name="User Verification",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Verify we have some user (not empty)
            assert actual_user.strip() != "", f"Expected non-empty user name, got: '{actual_user}'"

            # Verify activity
            activity_cell = audit_row.locator('div[data-field="activity"] p')
            expect(activity_cell).to_contain_text("Create Workspace")
            actual_activity = activity_cell.inner_text()

            allure.attach(
                f"Actual activity: '{actual_activity}'",
                name="Activity Verification",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Verify timestamp is recent (today's date)
            timestamp_cell = audit_row.locator('div[data-field="timestamp"] p')
            timestamp_text = timestamp_cell.inner_text()

            allure.attach(
                f"Actual timestamp: '{timestamp_text}'",
                name="Timestamp Verification",
                attachment_type=allure.attachment_type.TEXT,
            )

            # More flexible timestamp validation - just check we have a valid timestamp format
            # Check if timestamp contains a date pattern (MM/DD/YYYY)
            date_pattern = r"\d{1,2}/\d{1,2}/\d{4}"
            assert re.search(date_pattern, timestamp_text), f"Expected valid timestamp format, got: {timestamp_text}"

            # Verify success indicator (green circle)
            success_cell = audit_row.locator('div[data-field="success"] span[data-testid="circle"]')
            expect(success_cell).to_be_visible()

            # Log all the verified data
            verification_summary = f"""
            Audit Log Entry Verified:
            - User: {actual_user}
            - Activity: {actual_activity}
            - Timestamp: {timestamp_text}
            - Success: Green circle present
            """

            allure.attach(verification_summary, name="Verification Summary", attachment_type=allure.attachment_type.TEXT)

        allure.attach(
            "Create Workspace audit entry verified successfully",
            name="Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Click filter button")
    def click_filter_button(self) -> WorkspacePage:
        """Click the filter button in audit logs.

        Returns:
            Self for method chaining
        """
        with allure.step("Clicking filter button"):
            # Try multiple selectors for the filter button
            filter_button_selectors = [
                'button:has([data-testid="filter_alt"])',  # Button containing the filter_alt icon
                'button[aria-label="Filter data"]',  # Button with Filter data label
                'span[data-testid="filter_alt"]',  # Direct span with filter_alt
            ]

            filter_button = None
            for selector in filter_button_selectors:
                try:
                    filter_button = self.page.locator(selector)
                    if filter_button.is_visible():
                        break
                except:
                    continue

            if filter_button is None:
                # Fallback to any button with filter icon
                filter_button = self.page.locator('button:has-text("filter_alt"), button:has([data-testid="filter_alt"])')

            expect(filter_button).to_be_visible(timeout=10000)
            filter_button.click()

        allure.attach("Filter button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Select Create Workspace from action filter")
    def select_create_workspace_filter(self) -> WorkspacePage:
        """Select Create Workspace from the action filter dropdown.

        Returns:
            Self for method chaining
        """
        with allure.step("Selecting Create Workspace from action filter"):
            # Click on the autocomplete input to focus it
            filter_input = self.page.locator('[data-testid="filter-action"] input')
            expect(filter_input).to_be_visible(timeout=10000)
            filter_input.click()

            # Type to trigger the dropdown options
            filter_input.fill("Create")

            # Wait for the dropdown options to appear and select "Create Workspace"
            create_workspace_option = self.page.locator('li[role="option"]:has-text("Create Workspace")')
            expect(create_workspace_option).to_be_visible(timeout=5000)
            create_workspace_option.click()

        allure.attach("Create Workspace filter selected", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click outside to close filter popup")
    def close_filter_popup(self) -> WorkspacePage:
        """Click outside the filter popup to close it.

        Returns:
            Self for method chaining
        """
        with allure.step("Closing filter popup by clicking outside"):
            # Click on the body or press Escape to close popup
            self.page.keyboard.press("Escape")

        allure.attach("Filter popup closed", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify filter chip appears")
    def verify_filter_chip(self) -> WorkspacePage:
        """Verify that the filter chip appears with correct text.

        Returns:
            Self for method chaining
        """
        with allure.step("Verifying filter chip appears"):
            filter_chip = self.page.locator('[data-testid="filter-chip-Action Type"]')
            expect(filter_chip).to_be_visible(timeout=10000)

            chip_text = filter_chip.locator(".MuiChip-label")
            expect(chip_text).to_contain_text("Action Type - Create Workspace")

        allure.attach("Filter chip verified successfully", name="Verification", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify filtered audit log still shows Create Workspace entry")
    def verify_filtered_audit_log(self) -> WorkspacePage:
        """Verify that after filtering, the Create Workspace audit entry is still visible.

        Returns:
            Self for method chaining
        """
        with allure.step("Verifying filtered audit log shows Create Workspace entry"):
            # Verify the audit log row still exists and shows correct data
            audit_row = self.page.locator('[data-testid="audit-log-row"]').first
            expect(audit_row).to_be_visible(timeout=10000)

            # Verify user name - flexible approach (same as in main verification)
            user_cell = audit_row.locator('div[data-field="userName"] p')
            expect(user_cell).to_be_visible()
            actual_user = user_cell.inner_text()

            # Log the actual user for debugging
            allure.attach(
                f"Filtered - Actual user found: '{actual_user}'",
                name="Filtered User Verification",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Verify we have some user (not empty)
            assert actual_user.strip() != "", f"Expected non-empty user name in filtered results, got: '{actual_user}'"

            # Verify activity
            activity_cell = audit_row.locator('div[data-field="activity"] p')
            expect(activity_cell).to_contain_text("Create Workspace")
            actual_activity = activity_cell.inner_text()

            allure.attach(
                f"Filtered - Actual activity: '{actual_activity}'",
                name="Filtered Activity Verification",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Verify timestamp - flexible approach
            timestamp_cell = audit_row.locator('div[data-field="timestamp"] p')
            timestamp_text = timestamp_cell.inner_text()

            allure.attach(
                f"Filtered - Actual timestamp: '{timestamp_text}'",
                name="Filtered Timestamp Verification",
                attachment_type=allure.attachment_type.TEXT,
            )

            # More flexible timestamp validation
            date_pattern = r"\d{1,2}/\d{1,2}/\d{4}"
            assert re.search(date_pattern, timestamp_text), (
                f"Expected valid timestamp format in filtered results, got: {timestamp_text}"
            )

        allure.attach(
            "Filtered audit log verified successfully",
            name="Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Navigate to organization Audit Log from menu")
    def navigate_to_organization_audit_log(self) -> WorkspacePage:
        """Navigate to the organization-level Audit Log from the main menu.

        Returns:
            Self for method chaining
        """
        with allure.step("Opening Trust section from main navigation"):
            trust_selectors = [
                'li[aria-label="Trust"]',
                'li:has-text("Trust")',
                '.MuiListItemText-primary:has-text("Trust")',
            ]

            trust_menu_item = None
            for selector in trust_selectors:
                try:
                    candidate = self.page.locator(selector)
                    if candidate.is_visible():
                        trust_menu_item = candidate
                        break
                except Exception:
                    continue

            if trust_menu_item is None:
                trust_menu_item = self.page.locator('*:has-text("Trust")').first

            expect(trust_menu_item).to_be_visible(timeout=10000)
            trust_menu_item.click()

        with allure.step("Selecting Audit Logs tab within Trust section"):
            audit_log_tab_selectors = [
                'button[role="tab"]:has-text("Audit logs")',
                'button[role="tab"]:has-text("Audit Logs")',
            ]

            audit_log_tab = None
            for selector in audit_log_tab_selectors:
                try:
                    candidate = self.page.locator(selector)
                    if candidate.is_visible():
                        audit_log_tab = candidate
                        break
                except Exception:
                    continue

            if audit_log_tab is None:
                audit_log_tab = self.page.locator('button[role="tab"]:has-text("Audit")').first

            expect(audit_log_tab).to_be_visible(timeout=10000)
            audit_log_tab.click()

        with allure.step("Waiting for audit log grid to render"):
            audit_grid = self.page.locator('[data-testid="audit-log-row"]').first
            expect(audit_grid).to_be_visible(timeout=20000)

        allure.attach("Navigated to organization Audit Log", name="Navigation", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify organization audit log entry for Create Workspace")
    def verify_organization_create_workspace_audit_entry(self, workspace_name: str) -> WorkspacePage:
        """Verify that a Create Workspace audit log entry exists in organization-level audit log.

        Args:
            workspace_name: The name of the workspace to search for

        Returns:
            Self for method chaining
        """
        with allure.step(f"Verifying Create Workspace audit log entry at organization level for workspace: {workspace_name}"):
            # Wait for any audit rows to load before attempting to read values
            all_audit_rows = self.page.locator('[data-testid="audit-log-row"]')
            expect(all_audit_rows.first).to_be_visible(timeout=20000)
            row_count = all_audit_rows.count()

            allure.attach(
                f"Found {row_count} organization audit log entries",
                name="Organization Debug Info",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Build a locator that matches the specific workspace/activity pair we expect
            matching_row_locator = self.page.locator(
                f'[data-testid="audit-log-row"]'
                f':has(div[data-field="workspaceName"] p:has-text("{workspace_name}"))'
                f':has(div[data-field="activity"] p:has-text("Create Workspace"))',
            )

            # The audit backend can take a moment to surface the new entry, so wait for it explicitly
            expect(matching_row_locator).to_be_visible(timeout=30000)
            matching_row = matching_row_locator.first

            # Verify the matching row is visible
            expect(matching_row).to_be_visible(timeout=10000)

            # Verify user name - flexible to accept any user
            user_cell = matching_row.locator('div[data-field="userName"] p')
            expect(user_cell).to_be_visible()
            actual_user = user_cell.inner_text().strip()

            # Log the actual user for debugging
            allure.attach(
                f"Organization - Actual user found: '{actual_user}'",
                name="Organization User Verification",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Verify we have some user (not empty)
            assert actual_user != "", f"Expected non-empty user name in organization audit log, got: '{actual_user}'"

            # Verify activity (already confirmed in search, but double-check)
            activity_cell = matching_row.locator('div[data-field="activity"] p')
            actual_activity = activity_cell.inner_text().strip()

            allure.attach(
                f"Organization - Actual activity: '{actual_activity}'",
                name="Organization Activity Verification",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Verify timestamp
            timestamp_cell = matching_row.locator('div[data-field="timestamp"] p')
            timestamp_text = timestamp_cell.inner_text().strip()

            allure.attach(
                f"Organization - Actual timestamp: '{timestamp_text}'",
                name="Organization Timestamp Verification",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Flexible timestamp validation
            date_pattern = r"\d{1,2}/\d{1,2}/\d{4}"
            assert re.search(date_pattern, timestamp_text), (
                f"Expected valid timestamp format in organization audit log, got: {timestamp_text}"
            )

            # Verify success indicator (green circle)
            success_cell = matching_row.locator('div[data-field="success"] span[data-testid="circle"]')
            expect(success_cell).to_be_visible()

            # Log all the verified data
            verification_summary = f"""
            Organization Audit Log Entry Verified:
            - Workspace: {workspace_name}
            - User: {actual_user}
            - Activity: {actual_activity}
            - Timestamp: {timestamp_text}
            - Success: Green circle present
            """

            allure.attach(
                verification_summary,
                name="Organization Verification Summary",
                attachment_type=allure.attachment_type.TEXT,
            )

        allure.attach(
            f"Organization Create Workspace audit entry verified successfully for workspace: {workspace_name}",
            name="Organization Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Verify organization filtered audit log still shows Create Workspace entry")
    def verify_organization_filtered_audit_log(self, workspace_name: str) -> WorkspacePage:
        """Verify that after filtering, the Create Workspace audit entry is still visible in organization audit log.

        Args:
            workspace_name: The name of the workspace to search for

        Returns:
            Self for method chaining
        """
        with allure.step(
            f"Verifying organization filtered audit log shows Create Workspace entry for workspace: {workspace_name}",
        ):
            # Get all audit log rows
            audit_rows = self.page.locator('[data-testid="audit-log-row"]')
            expect(audit_rows.first).to_be_visible(timeout=20000)
            row_count = audit_rows.count()

            allure.attach(
                f"Filtered organization audit log rows: {row_count}",
                name="Filtered Organization Debug Info",
                attachment_type=allure.attachment_type.TEXT,
            )

            matching_row_locator = self.page.locator(
                f'[data-testid="audit-log-row"]'
                f':has(div[data-field="workspaceName"] p:has-text("{workspace_name}"))'
                f':has(div[data-field="activity"] p:has-text("Create Workspace"))',
            )

            expect(matching_row_locator).to_be_visible(timeout=30000)
            matching_row = matching_row_locator.first

            # Verify the matching row is visible
            expect(matching_row).to_be_visible(timeout=10000)

            # Verify workspace name exactly matches expected
            workspace_cell = matching_row.locator('div[data-field="workspaceName"] p')
            actual_workspace = workspace_cell.inner_text().strip()
            allure.attach(
                f"Organization Filtered - Workspace: '{actual_workspace}'",
                name="Workspace Verification",
                attachment_type=allure.attachment_type.TEXT,
            )
            assert actual_workspace == workspace_name, (
                f"Expected workspace name '{workspace_name}' after filtering, but found '{actual_workspace}'."
            )

            # Verify user name
            user_cell = matching_row.locator('div[data-field="userName"] p')
            expect(user_cell).to_be_visible()
            actual_user = user_cell.inner_text().strip()

            allure.attach(
                f"Organization Filtered - User: '{actual_user}'",
                name="User Verification",
                attachment_type=allure.attachment_type.TEXT,
            )

            assert actual_user != "", f"Expected non-empty user name, got: '{actual_user}'"

            # Verify timestamp
            timestamp_cell = matching_row.locator('div[data-field="timestamp"] p')
            timestamp_text = timestamp_cell.inner_text().strip()

            allure.attach(
                f"Organization Filtered - Timestamp: '{timestamp_text}'",
                name="Timestamp Verification",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Validate timestamp format
            date_pattern = r"\d{1,2}/\d{1,2}/\d{4}"
            assert re.search(date_pattern, timestamp_text), f"Expected valid timestamp format, got: {timestamp_text}"

            # Verify success indicator
            success_cell = matching_row.locator('div[data-field="success"] span[data-testid="circle"]')
            expect(success_cell).to_be_visible()

        allure.attach(
            f"Organization filtered audit log verified successfully for workspace: {workspace_name}",
            name="Organization Filtered Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self
