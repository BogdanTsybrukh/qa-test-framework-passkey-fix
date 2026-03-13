"""Job creation and execution UI tests."""

import random
import string
from pathlib import Path

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.dataset_page import DatasetPage
from qa_test_framework.pages.jobs_page import JobResultRow, JobsPage
from qa_test_framework.pages.workspace_page import WorkspacePage


@allure.epic("Workspace Jobs")
@allure.feature("Job Execution")
@pytest.mark.regression
@pytest.mark.ui
class TestJobExecution:
    """Happy-path tests for creating and running jobs within a workspace."""

    schema_path = Path(__file__).resolve().parent.parent / "datasets" / "dataprovider" / "random_header.csv"
    data_path = Path(__file__).resolve().parent.parent / "datasets" / "dataprovider" / "random_data.csv"

    @staticmethod
    def _generate_job_name(prefix: str = "qa-job") -> str:
        """Generate a random job name."""
        suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
        return f"{prefix}-{suffix}"

    @allure.story("Create and run PySpark job using shared dataset")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    def test_create_and_run_pyspark_job(self, authenticated_page: Page) -> None:
        """Validate end-to-end job execution flow using shared dataset."""
        workspace_page = WorkspacePage(authenticated_page)
        dataset_page = DatasetPage(authenticated_page)
        jobs_page = JobsPage(authenticated_page)

        workspace_name = workspace_page.generate_workspace_name()
        workspace_description = f"Automated workspace for job execution test - {workspace_name}"
        dataset_name = DatasetPage.generate_dataset_name(prefix="qa-job-dataset")
        dataset_description = DatasetPage.build_dataset_description(dataset_name)
        job_name = self._generate_job_name()
        job_description = f"Automated PySpark job created for workspace {workspace_name}"

        allure.attach(
            f"Workspace: {workspace_name}\nDataset: {dataset_name}\nJob: {job_name}",
            name="Test Data Summary",
            attachment_type=allure.attachment_type.TEXT,
        )

        with allure.step("Create workspace for job execution"):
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

        with allure.step("Create job and open query editor"):
            workspace_page.navigate_to_workspaces()
            workspace_page.open_workspace_by_name(workspace_name)
            jobs_page.open_jobs_tab()
            jobs_page.click_new_job()
            jobs_page.fill_job_name(job_name)
            jobs_page.fill_job_description(job_description)
            jobs_page.save_job()
            jobs_page.open_query_tab()

        with allure.step("Copy dataset definition to clipboard and validate"):
            dataset_definition = jobs_page.copy_dataset_definition(dataset_name)
            print(f"Dataset definition copied to clipboard:\n{dataset_definition}")
            allure.attach(
                dataset_definition,
                name="Dataset Definition from Clipboard",
                attachment_type=allure.attachment_type.TEXT,
            )

        with allure.step("Populate PySpark query script with shared dataset"):
            jobs_page.inject_dataset_definition(dataset_definition)
            updated_script = jobs_page.get_query_script()
            print(f"Updated script after dataset injection:\n{updated_script}")
            allure.attach(
                updated_script,
                name="Updated Query Script",
                attachment_type=allure.attachment_type.TEXT,
            )

        with allure.step("Submit and run the job"):
            jobs_page.submit_job()
            jobs_page.run_job()
            jobs_page.wait_for_job_completion(timeout=400000)

        with allure.step("Review job results and verify output"):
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

        with allure.step("Capture final job results screenshot"):
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(
                screenshot,
                name="Job Results",
                attachment_type=allure.attachment_type.PNG,
            )

    @allure.story("Cancel running job owned by current user")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    def test_cancel_running_job_owned_by_user(self, authenticated_page: Page) -> None:
        """Validate job cancellation flow for job owners."""
        workspace_page = WorkspacePage(authenticated_page)
        dataset_page = DatasetPage(authenticated_page)
        jobs_page = JobsPage(authenticated_page)

        workspace_name = workspace_page.generate_workspace_name()
        dataset_name = DatasetPage.generate_dataset_name(prefix="qa-job-dataset")
        job_name = self._generate_job_name(prefix="qa-cancel-job")

        with allure.step("Create workspace for cancellation test"):
            workspace_page.create_workspace_flow(workspace_name, f"Workspace for job cancellation - {workspace_name}")

        with allure.step("Upload dataset and share with workspace"):
            dataset_page.open_datasets_section()
            dataset_page.create_dataset_via_local_upload(
                schema_path=self.schema_path,
                data_path=self.data_path,
                dataset_name=dataset_name,
                dataset_description=DatasetPage.build_dataset_description(dataset_name),
                wait_timeout=60000,
            )
            dataset_page.share_dataset_with_workspace(dataset_name, workspace_name, rows_per_page=100)

        with allure.step("Create job and submit for execution"):
            workspace_page.navigate_to_workspaces()
            workspace_page.open_workspace_by_name(workspace_name)
            jobs_page.open_jobs_tab()
            jobs_page.click_new_job()
            jobs_page.fill_job_name(job_name)
            jobs_page.fill_job_description(f"Cancellation flow test for {workspace_name}")
            jobs_page.save_job()
            jobs_page.open_query_tab()

        with allure.step("Populate PySpark script for cancellation test"):
            dataset_definition = jobs_page.copy_dataset_definition(dataset_name)
            allure.attach(
                dataset_definition,
                name="Cancellation Dataset Definition",
                attachment_type=allure.attachment_type.TEXT,
            )
            jobs_page.inject_dataset_definition(dataset_definition)
            cancellation_script = jobs_page.get_query_script()
            allure.attach(
                cancellation_script,
                name="Cancellation Query Script",
                attachment_type=allure.attachment_type.TEXT,
            )

        with allure.step("Submit job for cancellation flow"):
            jobs_page.submit_job()
            jobs_page.run_job()

        with allure.step("Cancel running job and verify failure banner"):
            jobs_page.cancel_job()
            jobs_page.wait_for_job_failure()

        with allure.step("Capture job cancellation state screenshot"):
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(
                screenshot,
                name="Job Cancellation State",
                attachment_type=allure.attachment_type.PNG,
            )

    @allure.story("Archive and unarchive draft job")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    def test_archive_and_unarchive_draft_job(self, authenticated_page: Page) -> None:
        """Ensure job owner can archive/unarchive a draft and resume editing."""
        workspace_page = WorkspacePage(authenticated_page)
        dataset_page = DatasetPage(authenticated_page)
        jobs_page = JobsPage(authenticated_page)

        workspace_name = workspace_page.generate_workspace_name()
        dataset_name = DatasetPage.generate_dataset_name(prefix="qa-job-dataset")
        job_name = self._generate_job_name(prefix="qa-archive-job")

        with allure.step("Create workspace for archival workflow"):
            workspace_page.create_workspace_flow(
                workspace_name,
                f"Workspace for job archival flow - {workspace_name}",
            )

        with allure.step("Upload dataset and share with workspace"):
            dataset_page.open_datasets_section()
            dataset_page.create_dataset_via_local_upload(
                schema_path=self.schema_path,
                data_path=self.data_path,
                dataset_name=dataset_name,
                dataset_description=DatasetPage.build_dataset_description(dataset_name),
                wait_timeout=60000,
            )
            dataset_page.share_dataset_with_workspace(dataset_name, workspace_name, rows_per_page=100)

        with allure.step("Create draft job and populate query"):
            workspace_page.navigate_to_workspaces()
            workspace_page.open_workspace_by_name(workspace_name)
            jobs_page.open_jobs_tab()
            jobs_page.click_new_job()
            jobs_page.fill_job_name(job_name)
            jobs_page.fill_job_description(f"Archival flow test for {workspace_name}")
            jobs_page.save_job()
            jobs_page.open_query_tab()
            dataset_definition = jobs_page.copy_dataset_definition(dataset_name)
            jobs_page.inject_dataset_definition(dataset_definition)

        with allure.step("Archive draft job and validate banner"):
            jobs_page.archive_job()
            jobs_page.verify_job_archived_banner()

        with allure.step("Unarchive job and resume execution"):
            jobs_page.unarchive_job()
            jobs_page.submit_job()
            jobs_page.run_job()
            jobs_page.cancel_job()

        with allure.step("Capture archival workflow state"):
            screenshot = authenticated_page.screenshot(full_page=True)
            allure.attach(
                screenshot,
                name="Job Archival Flow State",
                attachment_type=allure.attachment_type.PNG,
            )
