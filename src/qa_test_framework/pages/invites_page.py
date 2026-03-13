"""Workspaces invites page object."""

import contextlib

import allure
from playwright.sync_api import Locator, Page, expect


class InvitesPage:
    """Page Object Model for the workspace invites page."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.invites_grid_selector = "div.MuiDataGrid-root"
        self.accept_invite_button_selector = 'button[data-testid="action-accept invite"]'

    @allure.step("Wait for workspace invites page to load")
    def wait_for_page(self, timeout: int = 30000) -> InvitesPage:
        """Wait until the invites page is loaded."""
        with contextlib.suppress(Exception):
            self.page.wait_for_url("**/workspaces/invites**", timeout=timeout)
        invites_grid = self.page.locator(self.invites_grid_selector)
        expect(invites_grid).to_be_visible(timeout=timeout)
        return self

    def _get_invite_row(self, workspace_name: str) -> Locator:
        name_cell = self.page.locator('div.MuiDataGrid-cell[data-field="name"]').filter(has_text=workspace_name).first
        expect(name_cell).to_be_visible(timeout=30000)
        return name_cell.locator("xpath=ancestor::div[@role='row'][1]")

    @allure.step("Accept workspace invite for {workspace_name}")
    def accept_workspace_invite(self, workspace_name: str) -> InvitesPage:
        """Accept the workspace invite for the provided workspace name."""
        row = self._get_invite_row(workspace_name)
        accept_button = row.locator(self.accept_invite_button_selector).first
        expect(accept_button).to_be_visible(timeout=20000)
        accept_button.click()
        expect(row).to_be_hidden(timeout=30000)
        return self

    @allure.step("Decline workspace invite for {workspace_name}")
    def decline_workspace_invite(self, workspace_name: str) -> InvitesPage:
        """Decline the workspace invite for the provided workspace name."""
        row = self._get_invite_row(workspace_name)
        decline_button = row.locator('button[data-testid="action-decline invite"]').first
        expect(decline_button).to_be_visible(timeout=20000)
        decline_button.click()
        expect(row).to_be_hidden(timeout=30000)
        return self
