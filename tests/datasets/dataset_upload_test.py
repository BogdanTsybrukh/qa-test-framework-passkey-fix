"""Dataset upload tests using Playwright."""

from pathlib import Path

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.dataset_page import DatasetPage
from qa_test_framework.pages.workspace_page import WorkspacePage
from tests.datasets.dataprovider.storage_sources import (
    AWS_ACCESS_KEY_ENV,
    AWS_SECRET_KEY_ENV,
    AZURE_STORAGE_CONNECTION_STRING_ENV,
    StorageSourceData,
)


@allure.epic("Dataset Management")
@allure.feature("Dataset Upload")
@pytest.mark.regression
class TestDatasetUpload:
    """Test cases covering dataset upload workflows."""

    schema_path = Path(__file__).resolve().parent / "dataprovider" / "random_header.csv"
    simple_schema_path = Path(__file__).resolve().parent / "dataprovider" / "simple_header.csv"
    data_path = Path(__file__).resolve().parent / "dataprovider" / "random_data.csv"
    gcs_credentials_path = Path(__file__).resolve().parent / "dataprovider" / "gcs_credentials.json"

    @staticmethod
    def _skip_for_missing_envs(missing_envs: list[str], context: str) -> None:
        """Skip with a helpful message when mandatory env vars are absent."""
        if missing_envs:
            env_list = ", ".join(missing_envs)
            pytest.skip(f"{context} requires {env_list} to be set.")

    def _prepare_dataset_wizard(
        self,
        dataset_page: DatasetPage,
        dataset_name: str,
        dataset_description: str,
        schema_path: Path,
    ) -> None:
        """Run common steps to reach the dataset metadata stage."""
        with allure.step("Launch dataset upload wizard with schema file"):
            dataset_page.open_datasets_section()
            dataset_page.click_add_dataset()
            dataset_page.upload_schema_file(schema_path)
            dataset_page.click_next()

        with allure.step("Confirm schema mapping"):
            dataset_page.select_all_rows()
            dataset_page.click_next()

        with allure.step("Provide dataset metadata"):
            dataset_page.fill_dataset_name(dataset_name)
            dataset_page.fill_dataset_description(dataset_description)

    def _share_dataset_with_workspace_flow(
        self,
        dataset_page: DatasetPage,
        workspace_page: WorkspacePage,
        workspace_name: str,
        workspace_description: str,
        dataset_name: str,
        dataset_description: str,
    ) -> None:
        """Create workspace, upload dataset, and share it with the workspace."""
        with allure.step("Create workspace for sharing scenario"):
            workspace_page.create_workspace_flow(workspace_name, workspace_description)

        with allure.step("Upload dataset to be shared"):
            self._prepare_dataset_wizard(dataset_page, dataset_name, dataset_description, self.schema_path)
            dataset_page.upload_data_file(self.data_path)
            dataset_page.click_next()
            dataset_page.click_upload()
            dataset_page.confirm_upload()
            dataset_page.wait_for_dataset_visible(dataset_name, timeout=180000)

        with allure.step("Share dataset with created workspace"):
            dataset_page.select_dataset_checkbox(dataset_name)
            dataset_page.click_share_with_workspaces()
            dataset_page.set_share_modal_rows_per_page(100)
            dataset_page.select_workspace_in_share_modal(workspace_name)
            dataset_page.confirm_share()
            dataset_page.confirm_share_anyway_if_present()
            dataset_page.wait_for_share_success_alert()
            dataset_page.close_success_alert_if_present()

    @allure.story("Upload dataset with local CSV file")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.ui
    @pytest.mark.sanity
    def test_upload_dataset_with_local_file(self, authenticated_page: Page) -> None:
        """Validate uploading a dataset using a local CSV file."""
        dataset_page = DatasetPage(authenticated_page)
        dataset_name = DatasetPage.generate_dataset_name(prefix="qa-dataset-local")
        dataset_description = DatasetPage.build_dataset_description(dataset_name)

        allure.attach(
            f"Dataset name: {dataset_name}\nSchema file: {self.schema_path}\nData file: {self.data_path}",
            name="Local File Dataset Test Data",
            attachment_type=allure.attachment_type.TEXT,
        )

        self._prepare_dataset_wizard(dataset_page, dataset_name, dataset_description, self.schema_path)

        with allure.step("Attach CSV data file"):
            dataset_page.upload_data_file(self.data_path)
            dataset_page.click_next()

        with allure.step("Submit dataset for processing"):
            dataset_page.click_upload()
            dataset_page.confirm_upload()

        with allure.step("Validate dataset appears in catalog"):
            dataset_page.wait_for_dataset_visible(dataset_name, timeout=180000)
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(screenshot, name="Local Dataset Upload Result", attachment_type=allure.attachment_type.PNG)

    @allure.story("Upload dataset from Amazon S3")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.ui
    def test_upload_dataset_from_amazon_s3(self, authenticated_page: Page) -> None:
        """Validate uploading a dataset referencing data stored in Amazon S3."""
        dataset_page = DatasetPage(authenticated_page)
        dataset_name = DatasetPage.generate_dataset_name(prefix="qa-dataset-s3")
        dataset_description = DatasetPage.build_dataset_description(dataset_name)
        source_data = StorageSourceData.amazon_s3
        missing_envs = []
        if not source_data.access_key:
            missing_envs.append(AWS_ACCESS_KEY_ENV)
        if not source_data.secret_key:
            missing_envs.append(AWS_SECRET_KEY_ENV)
        self._skip_for_missing_envs(missing_envs, "Amazon S3 dataset upload")

        allure.attach(
            f"Dataset name: {dataset_name}\nSchema file: {self.simple_schema_path}\nS3 Bucket: {source_data.bucket_name}\nS3 File: {source_data.file_name}",
            name="Amazon S3 Dataset Test Data",
            attachment_type=allure.attachment_type.TEXT,
        )

        self._prepare_dataset_wizard(dataset_page, dataset_name, dataset_description, self.simple_schema_path)

        if source_data.access_key is None:
            pytest.fail("source_data.access_key is None")
        if source_data.secret_key is None:
            pytest.fail("source_data.secret_key is None")

        with allure.step("Configure Amazon S3 source"):
            dataset_page.select_data_source("Amazon S3")
            dataset_page.fill_amazon_s3_details(
                bucket_name=source_data.bucket_name,
                file_name=source_data.file_name,
                access_key=source_data.access_key,
                secret_key=source_data.secret_key,
            )
            dataset_page.click_next()

        with allure.step("Submit dataset for processing"):
            dataset_page.click_upload()
            dataset_page.confirm_upload()

        with allure.step("Validate dataset appears in catalog"):
            dataset_page.wait_for_dataset_visible(dataset_name, timeout=180000)
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(screenshot, name="Amazon S3 Dataset Upload Result", attachment_type=allure.attachment_type.PNG)

    @allure.story("Upload dataset from Azure Blob Storage")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.ui
    def test_upload_dataset_from_azure_blob(self, authenticated_page: Page) -> None:
        """Validate uploading a dataset referencing data stored in Azure Blob Storage."""
        dataset_page = DatasetPage(authenticated_page)
        dataset_name = DatasetPage.generate_dataset_name(prefix="qa-dataset-azure-blob")
        dataset_description = DatasetPage.build_dataset_description(dataset_name)
        source_data = StorageSourceData.azure_blob
        if not source_data.connection_string:
            pytest.skip(
                f"Azure Blob dataset upload requires {AZURE_STORAGE_CONNECTION_STRING_ENV} to be set.",
            )

        allure.attach(
            f"Dataset name: {dataset_name}\nSchema file: {self.simple_schema_path}\nAzure Container: {source_data.container_name}\nBlob Name: {source_data.blob_name}",
            name="Azure Blob Dataset Test Data",
            attachment_type=allure.attachment_type.TEXT,
        )

        self._prepare_dataset_wizard(dataset_page, dataset_name, dataset_description, self.simple_schema_path)

        with allure.step("Configure Azure Blob Storage source"):
            dataset_page.select_data_source("Azure Blob Storage")
            dataset_page.fill_azure_blob_details(
                container_name=source_data.container_name,
                blob_name=source_data.blob_name,
                connection_string=source_data.connection_string,
            )
            dataset_page.click_next()

        with allure.step("Submit dataset for processing"):
            dataset_page.click_upload()
            dataset_page.confirm_upload()

        with allure.step("Validate dataset appears in catalog"):
            dataset_page.wait_for_dataset_visible(dataset_name, timeout=180000)
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(screenshot, name="Azure Blob Dataset Upload Result", attachment_type=allure.attachment_type.PNG)

    @allure.story("Upload dataset from Azure File Storage")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.ui
    def test_upload_dataset_from_azure_file_storage(self, authenticated_page: Page) -> None:
        """Validate uploading a dataset referencing data stored in Azure File Storage."""
        dataset_page = DatasetPage(authenticated_page)
        dataset_name = DatasetPage.generate_dataset_name(prefix="qa-dataset-azure-file")
        dataset_description = DatasetPage.build_dataset_description(dataset_name)
        source_data = StorageSourceData.azure_file
        if not source_data.connection_string:
            pytest.skip(
                f"Azure File dataset upload requires {AZURE_STORAGE_CONNECTION_STRING_ENV} to be set.",
            )

        allure.attach(
            f"Dataset name: {dataset_name}\nSchema file: {self.simple_schema_path}\nAzure Share: {source_data.share_name}\nFile Path: {source_data.file_path}",
            name="Azure File Storage Dataset Test Data",
            attachment_type=allure.attachment_type.TEXT,
        )

        self._prepare_dataset_wizard(dataset_page, dataset_name, dataset_description, self.simple_schema_path)

        with allure.step("Configure Azure File Storage source"):
            dataset_page.select_data_source("Azure File Storage")
            dataset_page.fill_azure_file_details(
                share_name=source_data.share_name,
                file_path=source_data.file_path,
                connection_string=source_data.connection_string,
            )
            dataset_page.click_next()

        with allure.step("Submit dataset for processing"):
            dataset_page.click_upload()
            dataset_page.confirm_upload()

        with allure.step("Validate dataset appears in catalog"):
            dataset_page.wait_for_dataset_visible(dataset_name, timeout=180000)
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(screenshot, name="Azure File Storage Dataset Upload Result", attachment_type=allure.attachment_type.PNG)

    @allure.story("Upload dataset from Google Cloud Storage")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.ui
    @pytest.mark.sanity
    def test_upload_dataset_from_google_cloud_storage(self, authenticated_page: Page) -> None:
        """Validate uploading a dataset referencing data stored in Google Cloud Storage."""
        if not self.gcs_credentials_path.exists():
            pytest.skip(f"GCS credentials not found at {self.gcs_credentials_path}; skipping test.")

        dataset_page = DatasetPage(authenticated_page)
        dataset_name = DatasetPage.generate_dataset_name(prefix="qa-dataset-gcs")
        dataset_description = DatasetPage.build_dataset_description(dataset_name)
        source_data = StorageSourceData.google_cloud

        allure.attach(
            f"Dataset name: {dataset_name}\nSchema file: {self.simple_schema_path}\nGCS Bucket: {source_data.bucket_name}\nObject Name: {source_data.object_name}",
            name="Google Cloud Storage Dataset Test Data",
            attachment_type=allure.attachment_type.TEXT,
        )

        self._prepare_dataset_wizard(dataset_page, dataset_name, dataset_description, self.simple_schema_path)

        if source_data.json_credentials is None:
            pytest.fail("source_data.json_credentials is None")

        with allure.step("Configure Google Cloud Storage source"):
            dataset_page.select_data_source("Google Cloud Storage")
            dataset_page.fill_google_cloud_details(
                bucket_name=source_data.bucket_name,
                object_name=source_data.object_name,
                json_credentials=source_data.json_credentials,
            )
            dataset_page.click_next()

        with allure.step("Submit dataset for processing"):
            dataset_page.click_upload()
            dataset_page.confirm_upload()

        with allure.step("Validate dataset appears in catalog"):
            dataset_page.wait_for_dataset_visible(dataset_name, timeout=180000)
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(screenshot, name="GCS Dataset Upload Result", attachment_type=allure.attachment_type.PNG)

    @allure.story("Share dataset with workspace")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.ui
    @pytest.mark.sanity
    def test_share_dataset_with_workspace(self, authenticated_page: Page) -> None:
        """Create a workspace, upload a dataset, share it, and verify visibility inside the workspace."""
        workspace_page = WorkspacePage(authenticated_page)
        dataset_page = DatasetPage(authenticated_page)

        workspace_name = WorkspacePage.generate_workspace_name()
        workspace_description = f"Workspace for dataset sharing automation - {workspace_name}"
        dataset_name = DatasetPage.generate_dataset_name(prefix="qa-dataset-share")
        dataset_description = DatasetPage.build_dataset_description(dataset_name)

        allure.attach(
            f"Workspace name: {workspace_name}\nDataset name: {dataset_name}\nSchema file: {self.schema_path}\nData file: {self.data_path}",
            name="Dataset Sharing Test Data",
            attachment_type=allure.attachment_type.TEXT,
        )

        self._share_dataset_with_workspace_flow(
            dataset_page,
            workspace_page,
            workspace_name,
            workspace_description,
            dataset_name,
            dataset_description,
        )

        with allure.step("Verify dataset is visible within workspace datasets tab"):
            workspace_page.navigate_to_workspaces()
            workspace_page.open_workspace_by_name(workspace_name)
            workspace_page.open_datasets_tab()
            visible_dataset_name = workspace_page.verify_dataset_in_workspace(dataset_name, timeout=180000)
            assert visible_dataset_name == dataset_name, (
                f"Dataset '{dataset_name}' not found in workspace datasets. Found '{visible_dataset_name}'."
            )

            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(screenshot, name="Workspace Dataset Listing", attachment_type=allure.attachment_type.PNG)

    @allure.story("Revoke dataset from workspace")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.ui
    @pytest.mark.sanity
    def test_revoke_dataset_from_workspace(self, authenticated_page: Page) -> None:
        """Share a dataset with a workspace, revoke it, and verify it is removed."""
        workspace_page = WorkspacePage(authenticated_page)
        dataset_page = DatasetPage(authenticated_page)

        workspace_name = WorkspacePage.generate_workspace_name()
        workspace_description = f"Workspace for dataset revocation automation - {workspace_name}"
        dataset_name = DatasetPage.generate_dataset_name(prefix="qa-dataset-revoke")
        dataset_description = DatasetPage.build_dataset_description(dataset_name)

        allure.attach(
            f"Workspace name: {workspace_name}\nDataset name: {dataset_name}\nSchema file: {self.schema_path}\nData file: {self.data_path}",
            name="Dataset Revocation Test Data",
            attachment_type=allure.attachment_type.TEXT,
        )

        self._share_dataset_with_workspace_flow(
            dataset_page,
            workspace_page,
            workspace_name,
            workspace_description,
            dataset_name,
            dataset_description,
        )

        with allure.step("Navigate to workspace datasets tab"):
            workspace_page.navigate_to_workspaces()
            workspace_page.open_workspace_by_name(workspace_name)
            workspace_page.open_datasets_tab()
            workspace_page.verify_dataset_in_workspace(dataset_name, timeout=60000)

        with allure.step("Revoke dataset from workspace"):
            workspace_page.select_dataset_in_workspace(dataset_name)
            workspace_page.click_revoke_datasets()
            workspace_page.confirm_dataset_revocation()
            dataset_page.close_success_alert_if_present()

        with allure.step("Verify dataset is no longer listed"):
            workspace_page.wait_for_dataset_not_in_workspace(dataset_name, timeout=60000)
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(screenshot, name="Workspace Dataset Revocation Result", attachment_type=allure.attachment_type.PNG)

    @allure.story("Delete dataset from organization")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.ui
    @pytest.mark.sanity
    def test_delete_dataset_from_organization(self, authenticated_page: Page) -> None:
        """Create a dataset and delete it from the organization catalog."""
        dataset_page = DatasetPage(authenticated_page)
        dataset_name = DatasetPage.generate_dataset_name(prefix="qa-dataset-delete")
        dataset_description = DatasetPage.build_dataset_description(dataset_name)

        allure.attach(
            f"Dataset name: {dataset_name}\nSchema file: {self.schema_path}\nData file: {self.data_path}",
            name="Dataset Deletion Test Data",
            attachment_type=allure.attachment_type.TEXT,
        )

        with allure.step("Upload dataset to organization"):
            self._prepare_dataset_wizard(dataset_page, dataset_name, dataset_description, self.schema_path)
            dataset_page.upload_data_file(self.data_path)
            dataset_page.click_next()
            dataset_page.click_upload()
            dataset_page.confirm_upload()
            dataset_page.wait_for_dataset_visible(dataset_name, timeout=60000)

        with allure.step("Delete dataset from catalog"):
            dataset_page.select_dataset_checkbox(dataset_name)
            dataset_page.click_delete_datasets()
            dataset_page.confirm_delete()
            dataset_page.close_success_alert_if_present()

        with allure.step("Verify dataset no longer appears in catalog"):
            dataset_page.wait_for_dataset_not_visible(dataset_name, timeout=60000)
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(screenshot, name="Dataset Deletion Result", attachment_type=allure.attachment_type.PNG)
