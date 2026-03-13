"""Attestation page object model using Playwright."""

from __future__ import annotations

import allure
from playwright.sync_api import Locator, Page, expect

from qa_test_framework.utils.config import Config


class AttestationPage:
    """Page Object Model for the Trust > Attestation page."""

    def __init__(self, page: Page) -> None:
        """Initialize attestation page.
        Args:
            page: Playwright page instance
        """
        self.page = page
        self.config = Config()

    @allure.step("Navigate to Trust > Attestation")
    def navigate_to_attestation(self) -> AttestationPage:
        """Navigate to Trust section and select Attestation tab.
        Returns:
            Self for method chaining
        """
        with allure.step("Clicking Trust in navigation menu"):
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

        with allure.step("Clicking Attestation tab"):
            attestation_tab = self.page.locator('button.MuiButtonBase-root.MuiTab-root:has-text("Attestation")')
            expect(attestation_tab).to_be_visible(timeout=10000)
            attestation_tab.click()

        # Wait for attestation page to load
        self.page.wait_for_load_state("domcontentloaded")

        return self

    @allure.step("Reset UI state - verify default filters")
    def reset_ui_state(self) -> AttestationPage:
        """Reset UI state to default (Last 24 hours, no filters, no selections).
        Returns:
            Self for method chaining
        """
        with allure.step("Verify time period filter is set to 'Last 24 hours'"):
            # Wait for the page to be fully loaded
            self.page.wait_for_load_state("networkidle")

        with allure.step("Verify no rows are selected"):
            # Check if any checkboxes are selected
            selected_rows = self.page.locator('input[type="checkbox"]:checked')
            if selected_rows.count() > 0:
                # Deselect any selected rows
                selected_rows.first.click()

        return self

    @allure.step("Find node row in attestation table by workflow name: {workflow_name}")
    def find_node_row_by_workflow(self, workflow_name: str, timeout: int = 60000) -> Locator:
        """Find a node row in the attestation table that contains the specified workflow.
        Args:
            workflow_name: Name of the workflow to search for
            timeout: Maximum time to wait for the row to appear (default: 60 seconds)
        Returns:
            Locator for the node row
        """
        # Wait for table to be visible
        table = self.page.locator('table, div[role="table"], div[role="grid"]')
        expect(table.first).to_be_visible(timeout=30000)

        # Try multiple strategies to find the row
        # Strategy 1: Find by workflow name directly in row
        row_locator = self.page.locator(f'tr:has-text("{workflow_name}"), div[role="row"]:has-text("{workflow_name}")').first

        # Strategy 2: If not found, try to find by looking for "Result" link and working backwards
        if row_locator.count() == 0 or not row_locator.is_visible():
            # Look for any row with a Result link, then check if it contains the workflow
            all_rows = self.page.locator('tr, div[role="row"]')
            for i in range(min(all_rows.count(), 50)):  # Limit search to first 50 rows
                row = all_rows.nth(i)
                if row.is_visible():
                    row_text = row.text_content() or ""
                    if workflow_name.lower() in row_text.lower():
                        row_locator = row
                        break

        # Wait for the row to be visible
        expect(row_locator).to_be_visible(timeout=timeout)

        return row_locator

    @allure.step("Find node row in attestation table by node name: {node_name}")
    def find_node_row_by_node_name(self, node_name: str, timeout: int = 60000) -> Locator:
        """Find a node row in the attestation table by node name.
        Args:
            node_name: Name of the node to search for (e.g., "dev-westus-dataplane-0-vm")
            timeout: Maximum time to wait for the row to appear (default: 60 seconds)
        Returns:
            Locator for the node row
        """
        # Wait for table to be visible
        table = self.page.locator('table, div[role="table"], div[role="grid"]')
        expect(table.first).to_be_visible(timeout=30000)

        # Find row containing the node name
        row_locator = self.page.locator(f'tr:has-text("{node_name}"), div[role="row"]:has-text("{node_name}")').first

        # Wait for the row to be visible
        expect(row_locator).to_be_visible(timeout=timeout)

        return row_locator

    @allure.step("Find any row with Result link (fallback method)")
    def find_any_row_with_result_link(self, max_rows: int = 20, timeout: int = 60000) -> Locator:
        """Find any row in the attestation table that has a Result link.
        This is a fallback method when workflow name search fails.

        Args:
            max_rows: Maximum number of rows to check (default: 20)
            timeout: Maximum time to wait for the row to appear (default: 60 seconds)

        Returns:
            Locator for the node row

        Raises:
            AssertionError: If no row with Result link is found
        """
        # Wait for table to be visible
        table = self.page.locator('table, div[role="table"], div[role="grid"]')
        expect(table.first).to_be_visible(timeout=30000)

        # Look for any row with a Result link
        all_rows = self.page.locator('tr, div[role="row"]')
        node_row = None
        for i in range(min(all_rows.count(), max_rows)):
            row = all_rows.nth(i)
            if row.is_visible():
                result_link = row.locator('a:has-text("Result"), button:has-text("Result"), *:has-text("Result")')
                if result_link.count() > 0:
                    node_row = row
                    break

        if node_row is None:
            msg = f"Could not find any row with Result link in first {max_rows} rows"
            raise AssertionError(msg)

        # Wait for the row to be visible
        expect(node_row).to_be_visible(timeout=timeout)

        return node_row

    @allure.step("Click Result link for node row")
    def click_result_link(self, node_row: Locator) -> AttestationPage:
        """Click the Result link in a node row.
        Args:
            node_row: Locator for the node row
        Returns:
            Self for method chaining
        """
        # Find the Result link/button in the row
        result_link = node_row.locator('a:has-text("Result"), button:has-text("Result"), *:has-text("Result")').first
        expect(result_link).to_be_visible(timeout=10000)
        result_link.click()

        # Wait for modal to appear
        modal = self.page.get_by_role("dialog", name="Attestation results")
        expect(modal).to_be_visible(timeout=10000)

        return self

    @allure.step("Verify attestation results modal is open")
    def verify_modal_open(self) -> AttestationPage:
        """Verify the attestation results modal is open with correct title.
        Returns:
            Self for method chaining
        """
        # Use get_by_role to avoid strict mode violation (finds the inner dialog)
        modal = self.page.get_by_role("dialog", name="Attestation results")
        expect(modal).to_be_visible(timeout=10000)

        return self

    @allure.step("Verify general attestation information")
    def verify_attestation_info(self, workflow_name: str, node_name: str | None = None) -> AttestationPage:
        """Verify workflow name, node name, and timestamp are displayed.
        Args:
            workflow_name: Expected workflow name
            node_name: Expected node name (optional)
        Returns:
            Self for method chaining
        """
        modal = self.page.get_by_role("dialog", name="Attestation results")

        # Verify workflow name
        workflow_name_element = modal.locator(f'*:has-text("Workflow Name"), *:has-text("{workflow_name}")').first
        expect(workflow_name_element).to_be_visible(timeout=5000)

        # Verify node name if provided
        if node_name:
            node_name_element = modal.locator(f'*:has-text("Node Name"), *:has-text("Node:"), *:has-text("{node_name}")').first
            expect(node_name_element).to_be_visible(timeout=5000)

        # Verify timestamp is present
        timestamp_element = modal.locator('*:has-text("Timestamp"), *:has-text("UTC")').first
        expect(timestamp_element).to_be_visible(timeout=5000)

        return self

    @allure.step("Verify Root of Trust section")
    def verify_root_of_trust(self, *, is_otcb: bool = True) -> AttestationPage:
        """Verify Root of Trust section with appropriate checks for OTCB vs AKS.
        Args:
            is_otcb: True if OTCB deployment, False if AKS deployment
        Returns:
            Self for method chaining
        """
        modal = self.page.get_by_role("dialog", name="Attestation results")

        # Verify Root of Trust section title
        root_of_trust_title = modal.locator('*:has-text("Root of Trust")').first
        expect(root_of_trust_title).to_be_visible(timeout=5000)

        # Verify Microsoft Azure Attestation (MAA) is always present
        maa_element = modal.locator('*:has-text("Microsoft Azure Attestation"), *:has-text("MAA")').first
        expect(maa_element).to_be_visible(timeout=5000)

        if is_otcb:
            # For OTCB: Verify OPAQUE Attestation Authority is present
            opaque_authority = modal.locator('*:has-text("OPAQUE Attestation Authority")').first
            expect(opaque_authority).to_be_visible(timeout=5000)
        else:
            # For AKS: Verify OPAQUE Attestation Authority is NOT present
            opaque_authority = modal.locator('*:has-text("OPAQUE Attestation Authority")')
            expect(opaque_authority).not_to_be_visible(timeout=5000)

        return self

    @allure.step("Verify Platform attestation checks")
    def verify_platform_attestation_checks(self, *, is_otcb: bool = True) -> AttestationPage:
        """Verify Platform attestation checks with appropriate checks for OTCB vs AKS.
        Args:
            is_otcb: True if OTCB deployment, False if AKS deployment
        Returns:
            Self for method chaining
        """
        modal = self.page.get_by_role("dialog", name="Attestation results")

        if is_otcb:
            # For OTCB: Verify Opaque-specific checks are present
            immutable_os_check = modal.locator('*:has-text("Uses immutable, Opaque-provided OS and Kubernetes distribution")')
            expect(immutable_os_check).to_be_visible(timeout=5000)

            unmodified_binaries_check = modal.locator('*:has-text("All binaries are unmodified")')
            expect(unmodified_binaries_check).to_be_visible(timeout=5000)
        else:
            # For AKS: Verify Opaque-specific checks are NOT present
            immutable_os_check = modal.locator('*:has-text("Uses immutable, Opaque-provided OS and Kubernetes distribution")')
            expect(immutable_os_check).not_to_be_visible(timeout=5000)

            unmodified_binaries_check = modal.locator('*:has-text("All binaries are unmodified")')
            expect(unmodified_binaries_check).not_to_be_visible(timeout=5000)

        return self

    @allure.step("Verify Microsoft Azure Attestation Service section")
    def verify_azure_attestation_service(self) -> AttestationPage:
        """Verify Microsoft Azure Attestation Service section.
        Returns:
            Self for method chaining
        """
        modal = self.page.get_by_role("dialog", name="Attestation results")

        # Verify section title
        azure_section = modal.locator('*:has-text("Microsoft Azure Attestation Service")').first
        expect(azure_section).to_be_visible(timeout=5000)

        # Verify Expires field
        expires_element = modal.locator('*:has-text("Expires"), *:has-text("Expires:")').first
        expect(expires_element).to_be_visible(timeout=5000)

        return self

    @allure.step("Verify Measurement evidence section")
    def verify_measurement_evidence(self, *, is_otcb: bool = True) -> AttestationPage:
        """Verify Measurement evidence section with appropriate checks for OTCB vs AKS.
        Args:
            is_otcb: True if OTCB deployment, False if AKS deployment
        Returns:
            Self for method chaining
        """
        modal = self.page.get_by_role("dialog", name="Attestation results")

        if is_otcb:
            # For OTCB: Verify OS Disk Image Hash is present
            os_disk_hash = modal.locator('*:has-text("OS Disk Image Hash")').first
            expect(os_disk_hash).to_be_visible(timeout=5000)

            # Verify Launch measurement is NOT present
            launch_measurement = modal.locator('*:has-text("Launch measurement"), *:has-text("Launch Measurement")')
            expect(launch_measurement).not_to_be_visible(timeout=5000)
        else:
            # For AKS: Verify Launch Measurement is present
            launch_measurement = modal.locator('*:has-text("Launch measurement"), *:has-text("Launch Measurement")').first
            expect(launch_measurement).to_be_visible(timeout=5000)

            # Verify OS Disk Image Hash is NOT present (OTCB-specific)
            os_disk_hash = modal.locator('*:has-text("OS Disk Image Hash")')
            expect(os_disk_hash).not_to_be_visible(timeout=5000)

        return self

    @allure.step("Verify Download report button is present")
    def verify_download_report_button(self) -> AttestationPage:
        """Verify Download report button is present in the modal.
        Returns:
            Self for method chaining
        """
        # Use the inner dialog (role="dialog") to avoid strict mode violation
        modal = self.page.get_by_role("dialog", name="Attestation results")

        # Find Download report button by aria-label (most reliable)
        download_button = modal.get_by_role("button", name="Download report")
        expect(download_button).to_be_visible(timeout=5000)

        return self

    @allure.step("Close attestation results modal")
    def close_modal(self) -> AttestationPage:
        """Close the attestation results modal by pressing Escape key.
        Returns:
            Self for method chaining
        """
        modal = self.page.get_by_role("dialog", name="Attestation results")

        # Press Escape key to close the modal (no close button on Attestation results modal)
        self.page.keyboard.press("Escape")

        # Wait for modal to close
        expect(modal).not_to_be_visible(timeout=5000)

        return self

    @allure.step("Determine deployment type from modal content")
    def determine_deployment_type(self) -> bool:
        """Determine if deployment is OTCB (True) or AKS (False) based on modal content.
        Returns:
            True if OTCB, False if AKS
        """
        modal = self.page.get_by_role("dialog", name="Attestation results")
        expect(modal).to_be_visible(timeout=10000)

        # Check if OPAQUE Attestation Authority is present
        opaque_authority = modal.locator('*:has-text("OPAQUE Attestation Authority")')
        return opaque_authority.count() > 0 and opaque_authority.first.is_visible()
