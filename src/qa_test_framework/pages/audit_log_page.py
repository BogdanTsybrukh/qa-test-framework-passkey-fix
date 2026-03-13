"""Audit log page object model."""

import re
from pathlib import Path
from typing import Self

import allure
import pytest
from playwright.sync_api import Locator, Page, expect

from qa_test_framework.utils.config import Config


class AuditLogPage:
    """Page object for interacting with the organization audit log."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.base_url = Config.get_base_url()
        self.audit_row_selector = '[data-testid="audit-log-row"]'
        self.details_list_selector = "div.MuiDrawer-root ul.MuiList-root"
        self.json_tab_selector = 'button[role="tab"]:has-text("JSON")'
        self.json_pre_selector = '[data-testid="audit-log-json"]'
        self.export_logs_button_selector = 'button[aria-label="Export logs"]'

    @allure.step("Navigate to organization audit log")
    def navigate(self) -> Self:
        """Navigate directly to the organization audit log page."""
        target_url = f"{self.base_url}/#/main/audit-log"
        self.page.goto(target_url)
        self.page.wait_for_url("**/audit-log**", timeout=30000)
        try:
            rows_per_page = self.page.get_by_role("combobox").filter(has_text="10").first
            if rows_per_page.is_visible():
                rows_per_page.click()
                option_100 = self.page.get_by_role("option", name="100").first
                expect(option_100).to_be_visible(timeout=5000)
                option_100.click()
        except Exception:
            pass
        first_row = self.page.locator(self.audit_row_selector).first
        expect(first_row).to_be_visible(timeout=30000)
        return self

    @allure.step("Export audit logs and download zip")
    def download_export_logs_zip(self, *, download_dir: Path, timeout_ms: int = 30_000) -> Path:
        """Click Export logs and save the downloaded zip file.

        Args:
            download_dir: Directory where the zip should be saved.
            timeout_ms: Download timeout in milliseconds.

        Returns:
            Path to the saved zip file.
        """
        download_dir.mkdir(parents=True, exist_ok=True)

        export_button = self.page.locator(self.export_logs_button_selector).first
        if not export_button.is_visible():
            export_button = self.page.get_by_role("button", name="Export logs").first

        expect(export_button).to_be_visible(timeout=30_000)
        expect(export_button).to_be_enabled(timeout=30_000)

        with self.page.expect_download(timeout=timeout_ms) as download_info:
            export_button.click()

        download = download_info.value
        suggested_name = download.suggested_filename
        zip_path = download_dir / suggested_name
        download.save_as(str(zip_path))

        allure.attach(
            str(zip_path),
            name="Audit logs export zip path",
            attachment_type=allure.attachment_type.TEXT,
        )
        return zip_path

    @allure.step("Wait for audit log entry: {activity_name} for workspace: {workspace_name}")
    def wait_for_workspace_activity(
        self,
        *,
        activity_name: str,
        workspace_name: str,
        timeout_ms: int = 30_000,
    ) -> Self:
        """Wait until the audit log grid contains the expected workspace/activity entry."""
        matching_row = self.page.locator(
            f'[data-testid="audit-log-row"]'
            f':has(div[data-field="workspaceName"] p:has-text("{workspace_name}"))'
            f':has(div[data-field="activity"] p:has-text("{activity_name}"))',
        ).first
        expect(matching_row).to_be_visible(timeout=timeout_ms)
        return self

    def _has_activity(self, activity_name: str) -> bool:
        activity_locator = self.page.locator('div[data-field="activity"] p').filter(has_text=activity_name)
        return activity_locator.count() > 0

    def _activity_cell_locator(self, activity_name: str) -> Locator:
        return self.page.locator('div[data-field="activity"] p').filter(has_text=activity_name).first

    @allure.step("Open audit log details for activity: {activity_name}")
    def open_activity_details(self, activity_name: str) -> Self:
        """Open the side panel for the first audit log entry matching the activity name."""
        if not self._has_activity(activity_name):
            pytest.skip(f"No '{activity_name}' entries found in audit log")
        activity_locator = self._activity_cell_locator(activity_name)
        expect(activity_locator).to_be_visible(timeout=30000)
        row_locator = activity_locator.locator("xpath=ancestor::div[@data-testid='audit-log-row'][1]")
        expect(row_locator).to_be_visible(timeout=30000)
        row_locator.click()
        details_panel = self.page.locator(self.details_list_selector).first
        expect(details_panel).to_be_visible(timeout=10000)
        return self

    @allure.step("Validate audit log details exclude password references")
    def assert_details_exclude_password(self) -> Self:
        """Ensure that the details side panel does not contain password information."""
        details_panel = self.page.locator(self.details_list_selector).first
        expect(details_panel).to_be_visible(timeout=10000)
        details_text = details_panel.inner_text()
        allure.attach(details_text, name="Audit Log Details", attachment_type=allure.attachment_type.TEXT)
        assert re.search(r"password", details_text, re.IGNORECASE) is None, "Password information found in audit log details"
        return self

    @allure.step("Open JSON tab for audit log entry")
    def open_json_tab(self) -> Self:
        """Switch to the JSON tab in the audit log side panel."""
        json_tab = self.page.locator(self.json_tab_selector).first
        expect(json_tab).to_be_visible(timeout=10000)
        json_tab.click()
        json_pre = self.page.locator(self.json_pre_selector).first
        expect(json_pre).to_be_visible(timeout=10000)
        return self

    @allure.step("Validate audit log JSON excludes password references")
    def assert_json_excludes_password(self) -> Self:
        """Ensure that the audit log JSON payload does not contain password information."""
        json_pre = self.page.locator(self.json_pre_selector).first
        expect(json_pre).to_be_visible(timeout=10000)
        json_text = json_pre.inner_text()
        allure.attach(json_text, name="Audit Log JSON", attachment_type=allure.attachment_type.TEXT)
        assert re.search(r"password", json_text, re.IGNORECASE) is None, "Password information found in audit log JSON"
        return self
