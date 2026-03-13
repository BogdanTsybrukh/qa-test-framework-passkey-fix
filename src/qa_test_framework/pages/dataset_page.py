"""Dataset page object model using Playwright."""

import random
import re
import string
from pathlib import Path

import allure
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect


class DatasetPage:
    """Page Object Model for dataset management workflows."""

    def __init__(self, page: Page) -> None:
        """Initialize dataset page object.

        Args:
            page: Playwright page instance
        """
        self.page = page

        # Navigation selectors
        self.datasets_menu_button_name = "Datasets"
        self.add_dataset_button_selector = 'button[aria-label="Add dataset"]'

        # Wizard controls
        self.next_button_name = "Next"
        self.upload_button_name = "Upload"
        self.upload_dataset_button_name = "Upload dataset"
        self.select_all_checkbox_selector = 'input[name="select_all_rows"]'

        # Dataset details inputs
        self.dataset_name_input_selector = "#name-input"
        self.dataset_description_input_selector = "#description"
        self.data_source_combobox_selector = 'div[role="combobox"]'

        # File inputs (schema and data steps reuse the same identifier)
        self.file_input_selector = 'input[type="file"]'

        # Verification selector
        self.dataset_link_selector_template = 'a[aria-label="{dataset_name}"]'
        self.dataset_row_selector = 'div[role="row"]'
        self.dataset_share_button_selector = 'button[aria-label="Share with workspaces"]'
        self.share_modal_share_button_selector = 'button[aria-label="SHARE"]'
        self.share_anyway_button_selector = 'button[aria-label="Share Anyway"]'
        self.success_alert_selector = "div.MuiAlert-message"
        self.share_modal_close_button_selector = 'button[aria-label="Close"]'
        self.delete_datasets_button_selector = 'button[aria-label="delete datasets" i]'
        self.delete_confirm_button_selector = 'button[aria-label="Confirm"]'

    @allure.step("Open Datasets section")
    def open_datasets_section(self) -> DatasetPage:
        """Navigate to the datasets section."""
        with allure.step("Click Datasets navigation button"):
            # Use exact=True to match only "Datasets", not "delete datasets" or "download datasets"
            datasets_button = self.page.get_by_role(
                "button",
                name=self.datasets_menu_button_name,
                exact=True,
            )
            expect(datasets_button).to_be_visible(timeout=20000)
            datasets_button.click()

        return self

    @allure.step("Click Add dataset button")
    def click_add_dataset(self) -> DatasetPage:
        """Click the Add dataset button."""
        add_button = self.page.locator(self.add_dataset_button_selector)
        expect(add_button).to_be_visible(timeout=20000)
        add_button.click()
        return self

    @allure.step("Upload schema file: {schema_path}")
    def upload_schema_file(self, schema_path: Path) -> DatasetPage:
        """Upload the schema (header) file for the dataset."""
        resolved_path = schema_path.resolve()
        allure.attach(str(resolved_path), name="Schema File", attachment_type=allure.attachment_type.TEXT)

        self.page.wait_for_selector(self.file_input_selector, state="attached", timeout=20000)
        file_input = self.page.locator(self.file_input_selector).first
        file_input.set_input_files(str(resolved_path))
        return self

    @allure.step("Upload data file: {data_path}")
    def upload_data_file(self, data_path: Path) -> DatasetPage:
        """Upload the data file for the dataset."""
        resolved_path = data_path.resolve()
        allure.attach(str(resolved_path), name="Data File", attachment_type=allure.attachment_type.TEXT)

        self.page.wait_for_selector(self.file_input_selector, state="attached", timeout=20000)
        file_input = self.page.locator(self.file_input_selector).first
        file_input.set_input_files(str(resolved_path))
        return self

    @allure.step("Click Next in dataset wizard")
    def click_next(self) -> DatasetPage:
        """Advance to the next step in the dataset creation wizard."""
        next_button = self.page.locator('button[aria-label="Next Step"]')
        expect(next_button).to_be_visible(timeout=60000)
        expect(next_button).to_be_enabled(timeout=60000)
        next_button.click()
        return self

    @allure.step("Select dataset data source: {source_label}")
    def select_data_source(self, source_label: str) -> DatasetPage:
        """Select the dataset data source from the dropdown.

        Args:
            source_label: Visible label for the desired source
        """
        combobox = (
            self.page.locator(self.data_source_combobox_selector)
            .filter(
                has_text=re.compile(r"Upload local file|Amazon S3|Azure|Google", re.IGNORECASE),
            )
            .first
        )
        expect(combobox).to_be_visible(timeout=20000)
        combobox.click()

        option = self.page.get_by_role("option", name=source_label)
        expect(option).to_be_visible(timeout=20000)
        option.click()

        # Wait for combobox to reflect selection
        expect(combobox).to_have_text(re.compile(source_label, re.IGNORECASE), timeout=20000)
        return self

    @allure.step("Click Upload in dataset wizard")
    def click_upload(self) -> DatasetPage:
        """Click the Upload button to trigger dataset upload."""
        upload_button = self.page.locator('button[aria-label="Next Step"]:has-text("Upload")').first
        expect(upload_button).to_be_visible(timeout=30000)
        expect(upload_button).to_be_enabled(timeout=30000)
        upload_button.click()
        return self

    @allure.step("Confirm dataset upload")
    def confirm_upload(self) -> DatasetPage:
        """Confirm dataset upload in the modal dialog."""
        confirm_button = self.page.get_by_role("button", name=self.upload_dataset_button_name)
        expect(confirm_button).to_be_enabled(timeout=30000)
        confirm_button.click()
        return self

    @allure.step("Close success alert if visible")
    def close_success_alert_if_present(self, timeout: int = 5000) -> DatasetPage:
        """Close the success alert popup if it is present."""
        close_button = self.page.locator(self.share_modal_close_button_selector).first
        try:
            close_button.wait_for(state="visible", timeout=timeout)
        except PlaywrightTimeoutError:
            return self

        try:
            close_button.click(timeout=timeout)
            close_button.wait_for(state="detached", timeout=timeout)
            allure.attach("Closed success alert popup", name="Alert Dismissed", attachment_type=allure.attachment_type.TEXT)
        except PlaywrightTimeoutError:
            allure.attach(
                "Alert close button became unavailable before it could be clicked.",
                name="Alert Dismissed (Skipped)",
                attachment_type=allure.attachment_type.TEXT,
            )
        return self

    @allure.step("Select all schema fields")
    def select_all_rows(self) -> DatasetPage:
        """Select all rows (columns) when mapping schema fields."""
        checkbox_input = self.page.locator(self.select_all_checkbox_selector)
        expect(checkbox_input).to_be_attached(timeout=20000)

        # The checkbox input is visually hidden, so click the visible checkbox root.
        checkbox_root = checkbox_input.locator("xpath=ancestor::span[contains(@class, 'MuiButtonBase-root')]").first
        expect(checkbox_root).to_be_visible(timeout=20000)
        checkbox_root.click()

        expect(checkbox_input).to_be_checked(timeout=5000)
        return self

    @allure.step("Select dataset row for dataset: {dataset_name}")
    def select_dataset_checkbox(self, dataset_name: str) -> DatasetPage:
        """Select the checkbox for a dataset by name."""
        dataset_link_selector = self.dataset_link_selector_template.format(dataset_name=dataset_name)
        dataset_row = self.page.locator(self.dataset_row_selector, has=self.page.locator(dataset_link_selector))
        expect(dataset_row).to_be_visible(timeout=30000)

        checkbox_input = dataset_row.locator('input[name="select_row"]')
        expect(checkbox_input).to_be_attached(timeout=20000)

        checkbox_root = checkbox_input.locator("xpath=ancestor::span[contains(@class, 'MuiButtonBase-root')]").first
        expect(checkbox_root).to_be_visible(timeout=20000)
        checkbox_root.click()
        expect(checkbox_input).to_be_checked(timeout=5000)
        return self

    @allure.step("Click Share with workspaces")
    def click_share_with_workspaces(self) -> DatasetPage:
        """Click the Share with workspaces button."""
        share_button = self.page.locator(self.dataset_share_button_selector)
        expect(share_button).to_be_visible(timeout=20000)
        expect(share_button).to_be_enabled(timeout=20000)
        share_button.click()
        return self

    @allure.step("Set share modal rows per page to {rows}")
    def set_share_modal_rows_per_page(self, rows: int = 100) -> DatasetPage:
        """Adjust the share modal rows per page value."""
        share_dialog = self.page.locator('div[role="dialog"]').last
        expect(share_dialog).to_be_visible(timeout=20000)
        pagination_combobox = (
            share_dialog.locator('div[role="combobox"]')
            .filter(
                has_text=re.compile(r"\d+"),
            )
            .first
        )

        expect(pagination_combobox).to_be_visible(timeout=20000)
        pagination_combobox.click()

        option = self.page.get_by_role("option", name=str(rows))
        expect(option).to_be_visible(timeout=10000)
        option.click()

        expect(pagination_combobox).to_have_text(str(rows), timeout=10000)
        return self

    @allure.step("Select workspace {workspace_name} in share modal")
    def select_workspace_in_share_modal(self, workspace_name: str) -> DatasetPage:
        """Select a workspace within the share modal grid."""
        workspace_row = self.page.locator(
            self.dataset_row_selector,
            has=self.page.locator(f'p[aria-label="{workspace_name}"], a[aria-label="{workspace_name}"]'),
        )
        expect(workspace_row).to_be_visible(timeout=30000)

        checkbox_input = workspace_row.locator('input[name="select_row"]')
        expect(checkbox_input).to_be_attached(timeout=20000)

        checkbox_root = checkbox_input.locator("xpath=ancestor::span[contains(@class, 'MuiButtonBase-root')]").first
        expect(checkbox_root).to_be_visible(timeout=20000)
        checkbox_root.click()
        expect(checkbox_input).to_be_checked(timeout=5000)
        return self

    @allure.step("Confirm dataset share")
    def confirm_share(self) -> DatasetPage:
        """Click the SHARE button in the share modal."""
        share_button = self.page.locator(self.share_modal_share_button_selector)
        expect(share_button).to_be_visible(timeout=20000)
        expect(share_button).to_be_enabled(timeout=20000)
        share_button.click()
        return self

    @allure.step("Confirm Share Anyway if prompted")
    def confirm_share_anyway_if_present(self, timeout: int = 5000) -> DatasetPage:
        """Confirm the Share Anyway prompt when present."""
        share_anyway_button = self.page.locator(self.share_anyway_button_selector)
        try:
            expect(share_anyway_button).to_be_visible(timeout=timeout)
            expect(share_anyway_button).to_be_enabled(timeout=timeout)
            share_anyway_button.click()
        except AssertionError:
            # Share Anyway prompt did not appear; proceed without action.
            allure.attach(
                "Share Anyway prompt not present; proceeding without confirmation.",
                name="Share Confirmation",
                attachment_type=allure.attachment_type.TEXT,
            )
        return self

    @allure.step("Wait for share success alert: {expected_message}")
    def wait_for_share_success_alert(self, expected_message: str = "Datasets shared successfully") -> DatasetPage:
        """Wait for the share success alert message."""
        success_alert = self.page.locator(self.success_alert_selector, has_text=expected_message)
        expect(success_alert).to_be_visible(timeout=30000)
        allure.attach(
            f"Alert displayed: {success_alert.text_content()}",
            name="Share Success",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Click Delete datasets button")
    def click_delete_datasets(self) -> DatasetPage:
        """Click the delete datasets button."""
        delete_button = self.page.locator(self.delete_datasets_button_selector)
        expect(delete_button).to_be_visible(timeout=20000)
        expect(delete_button).to_be_enabled(timeout=20000)
        delete_button.click()
        return self

    @allure.step("Confirm dataset deletion")
    def confirm_delete(self) -> DatasetPage:
        """Confirm dataset deletion in the modal dialog."""
        confirm_button = self.page.locator(self.delete_confirm_button_selector)
        expect(confirm_button).to_be_visible(timeout=20000)
        expect(confirm_button).to_be_enabled(timeout=20000)
        confirm_button.click()
        return self

    @allure.step("Wait for dataset {dataset_name} to be removed from catalog")
    def wait_for_dataset_not_visible(self, dataset_name: str, timeout: int = 30000) -> DatasetPage:
        """Wait for the dataset to no longer appear in the datasets grid."""
        dataset_link_selector = self.dataset_link_selector_template.format(dataset_name=dataset_name)
        dataset_link = self.page.locator(dataset_link_selector)
        expect(dataset_link).to_be_hidden(timeout=timeout)
        allure.attach(
            f"Dataset '{dataset_name}' removed from catalog",
            name="Dataset Removal",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    def _fill_text_input_by_label(self, label: str, value: str) -> None:
        """Fill an input field identified by its label."""
        input_field = self.page.get_by_label(label, exact=True)
        expect(input_field).to_be_visible(timeout=20000)
        input_field.click()
        input_field.fill(value)

    @allure.step("Fill Amazon S3 source details")
    def fill_amazon_s3_details(self, *, bucket_name: str, file_name: str, access_key: str, secret_key: str) -> DatasetPage:
        """Populate the Amazon S3 storage configuration form."""
        self._fill_text_input_by_label("Bucket Name", bucket_name)
        self._fill_text_input_by_label("File Name", file_name)
        self._fill_text_input_by_label("Access Key", access_key)
        self._fill_text_input_by_label("Secret Key", secret_key)
        return self

    @allure.step("Fill Azure Blob Storage details")
    def fill_azure_blob_details(self, *, container_name: str, blob_name: str, connection_string: str) -> DatasetPage:
        """Populate the Azure Blob Storage configuration form."""
        self._fill_text_input_by_label("Container Name", container_name)
        self._fill_text_input_by_label("Blob Name", blob_name)
        self._fill_text_input_by_label("Connection String", connection_string)
        return self

    @allure.step("Fill Azure File Storage details")
    def fill_azure_file_details(self, *, share_name: str, file_path: str, connection_string: str) -> DatasetPage:
        """Populate the Azure File Storage configuration form."""
        self._fill_text_input_by_label("Share Name", share_name)
        self._fill_text_input_by_label("File Path", file_path)
        self._fill_text_input_by_label("Connection String", connection_string)
        return self

    @allure.step("Fill Google Cloud Storage details")
    def fill_google_cloud_details(self, *, bucket_name: str, object_name: str, json_credentials: str) -> DatasetPage:
        """Populate the Google Cloud Storage configuration form."""
        self._fill_text_input_by_label("Bucket Name", bucket_name)
        self._fill_text_input_by_label("Object Name", object_name)
        self._fill_text_input_by_label("JSON Credentials", json_credentials)
        return self

    @allure.step("Fill dataset name: {dataset_name}")
    def fill_dataset_name(self, dataset_name: str) -> DatasetPage:
        """Fill dataset name input."""
        name_input = self.page.locator(self.dataset_name_input_selector)
        expect(name_input).to_be_visible(timeout=20000)
        name_input.fill(dataset_name)
        return self

    @allure.step("Fill dataset description")
    def fill_dataset_description(self, description: str) -> DatasetPage:
        """Fill dataset description input."""
        description_input = self.page.locator(self.dataset_description_input_selector)
        expect(description_input).to_be_visible(timeout=20000)
        description_input.fill(description)
        return self

    @allure.step("Wait for dataset {dataset_name} to appear in catalog")
    def wait_for_dataset_visible(self, dataset_name: str, timeout: int = 30000) -> DatasetPage:
        """Wait for the dataset to be visible in the datasets grid."""
        dataset_link_selector = self.dataset_link_selector_template.format(dataset_name=dataset_name)
        dataset_link = self.page.locator(dataset_link_selector)
        expect(dataset_link).to_be_visible(timeout=timeout)
        self.close_success_alert_if_present()
        return self

    @allure.step("Create dataset via local file upload")
    def create_dataset_via_local_upload(
        self,
        *,
        schema_path: Path,
        data_path: Path,
        dataset_name: str,
        dataset_description: str,
        wait_timeout: int = 60000,
    ) -> DatasetPage:
        """Complete the dataset upload wizard using local files."""
        self.click_add_dataset()
        self.upload_schema_file(schema_path)
        self.click_next()
        self.select_all_rows()
        self.click_next()
        self.fill_dataset_name(dataset_name)
        self.fill_dataset_description(dataset_description)
        self.upload_data_file(data_path)
        self.click_next()
        self.click_upload()
        self.confirm_upload()
        self.wait_for_dataset_visible(dataset_name, timeout=wait_timeout)
        return self

    @allure.step("Share dataset {dataset_name} with workspace {workspace_name}")
    def share_dataset_with_workspace(
        self,
        dataset_name: str,
        workspace_name: str,
        *,
        rows_per_page: int = 100,
    ) -> DatasetPage:
        """Share an existing dataset with a workspace."""
        self.select_dataset_checkbox(dataset_name)
        self.click_share_with_workspaces()
        self.set_share_modal_rows_per_page(rows=rows_per_page)
        self.select_workspace_in_share_modal(workspace_name)
        self.confirm_share()
        self.confirm_share_anyway_if_present()
        self.wait_for_share_success_alert()
        self.close_success_alert_if_present()
        return self

    @staticmethod
    @allure.step("Generate random dataset name")
    def generate_dataset_name(prefix: str = "qa-dataset") -> str:
        """Generate a random dataset name with the specified prefix.

        Args:
            prefix: Prefix to use for dataset name

        Returns:
            Randomized dataset name
        """
        random_suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
        dataset_name = f"{prefix}-{random_suffix}"
        allure.attach(dataset_name, name="Generated Dataset Name", attachment_type=allure.attachment_type.TEXT)
        return dataset_name

    @staticmethod
    def build_dataset_description(dataset_name: str) -> str:
        """Construct a human-readable dataset description."""
        return f"Automated upload for dataset '{dataset_name}' created via Playwright QA flow."
