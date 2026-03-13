"""Job results export tests."""

from pathlib import Path

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.dataset_page import DatasetPage
from qa_test_framework.pages.jobs_page import JobResultRow, JobsPage
from qa_test_framework.pages.workspace_page import WorkspacePage
from qa_test_framework.utils.csv_assertions import (
    assert_export_matches_source,
    expected_ids_where_age_gt,
)


@allure.epic("Workspace Jobs")
@allure.feature("Job Execution")
@pytest.mark.regression
@pytest.mark.ui
class TestJobResultsExport:
    schema_path = Path(__file__).resolve().parent.parent / "datasets" / "dataprovider" / "random_header.csv"
    data_path = Path(__file__).resolve().parent.parent / "datasets" / "dataprovider" / "random_data.csv"

    @allure.story("Export Results downloads CSV with expected rows")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    def test_export_results_downloads_expected_csv(self, authenticated_page: Page, tmp_path: Path) -> None:
        workspace_page = WorkspacePage(authenticated_page)
        dataset_page = DatasetPage(authenticated_page)
        jobs_page = JobsPage(authenticated_page)

        workspace_name = workspace_page.generate_workspace_name()
        workspace_description = f"Automated workspace for export results test - {workspace_name}"
        dataset_name = DatasetPage.generate_dataset_name(prefix="qa-export-results-dataset")
        dataset_description = DatasetPage.build_dataset_description(dataset_name)
        job_name = f"qa-export-results-{workspace_name[-6:]}"

        with allure.step("Create workspace"):
            workspace_page.create_workspace_flow(workspace_name, workspace_description)

        with allure.step("Upload dataset and share with workspace"):
            dataset_page.open_datasets_section()
            dataset_page.create_dataset_via_local_upload(
                schema_path=self.schema_path,
                data_path=self.data_path,
                dataset_name=dataset_name,
                dataset_description=dataset_description,
                wait_timeout=60000,
            )
            dataset_page.share_dataset_with_workspace(dataset_name, workspace_name, rows_per_page=100)

        with allure.step("Create job and execute to completion"):
            workspace_page.navigate_to_workspaces()
            workspace_page.open_workspace_by_name(workspace_name)
            jobs_page.open_jobs_tab()
            jobs_page.click_new_job()
            jobs_page.fill_job_name(job_name)
            jobs_page.fill_job_description(f"Automated job for export results - {workspace_name}")
            jobs_page.save_job()
            jobs_page.open_query_tab()

            dataset_definition = jobs_page.copy_dataset_definition(dataset_name)
            jobs_page.inject_dataset_definition(dataset_definition)

            jobs_page.submit_job()
            jobs_page.run_job()
            jobs_page.wait_for_job_completion(timeout=400000)

        with allure.step("Open results view and validate a known row exists"):
            jobs_page.acknowledge_sensitive_data()
            jobs_page.view_results_and_logs()

            expected_row = JobResultRow(
                id=1,
                first_name="Catalin",
                last_name="Bogatoiu",
                age=31,
                email="catalin.bogatoiu@example.com",
                phone="+40-721-000-001",
                country="Romania",
                signup_date="2023-01-15",
                balance="1234.56",
                is_active=True,
            )
            jobs_page.verify_job_result_row(expected_row)

        with allure.step("Export Results and verify downloaded CSV content"):
            csv_path = jobs_page.download_export_results_csv(download_dir=tmp_path)

            assert csv_path.exists(), f"Expected CSV to be saved at {csv_path}"
            assert csv_path.suffix.lower() == ".csv", f"Expected a .csv download, got: {csv_path.name}"
            expected_ids = expected_ids_where_age_gt(self.data_path, threshold=30)
            assert_export_matches_source(exported_csv=csv_path, source_csv=self.data_path, expected_ids=expected_ids)
