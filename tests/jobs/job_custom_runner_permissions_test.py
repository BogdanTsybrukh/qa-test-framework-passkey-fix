"""Custom job runner permission tests."""

import random
import string
from pathlib import Path

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.dataset_page import DatasetPage
from qa_test_framework.pages.jobs_page import JobsPage
from qa_test_framework.pages.notifications_panel import NotificationsPanel
from qa_test_framework.pages.workspace_page import WorkspacePage
from qa_test_framework.utils.config import Config


@allure.epic("Workspace Jobs")
@allure.feature("Custom Job Runner Permissions")
@pytest.mark.ui
@pytest.mark.regression
class TestJobCustomRunnerPermissions:
    """Validate that only designated custom job runners can execute jobs."""

    schema_path = Path(__file__).resolve().parent.parent / "datasets" / "dataprovider" / "random_header.csv"
    data_path = Path(__file__).resolve().parent.parent / "datasets" / "dataprovider" / "random_data.csv"

    @staticmethod
    def _generate_job_name(prefix: str = "JOB_POLICY_CUSTOM_RUNNER") -> str:
        suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=5))
        return f"{prefix}-{suffix}"

    @allure.story("Restrict job execution to specific collaborator")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    def test_custom_job_runner_permissions(
        self,
        authenticated_page: Page,
        secondary_authenticated_page: Page,
    ) -> None:
        """Ensure that only selected custom job runners can execute a submitted job."""
        config = Config()

        if config.USERNAME_SECONDARY is None:
            pytest.skip("test requires USERNAME_SECONDARY to be set.")

        workspace_page_primary = WorkspacePage(authenticated_page)
        dataset_page = DatasetPage(authenticated_page)
        jobs_page_primary = JobsPage(authenticated_page)

        workspace_page_secondary = WorkspacePage(secondary_authenticated_page)
        notifications_secondary = NotificationsPanel(secondary_authenticated_page)
        jobs_page_secondary = JobsPage(secondary_authenticated_page)

        workspace_name = WorkspacePage.generate_workspace_name()
        workspace_description = f"Custom job runner workspace - {workspace_name}"
        dataset_name = DatasetPage.generate_dataset_name(prefix="JOB_POLICY_CUSTOM_RUNNER")
        dataset_description = DatasetPage.build_dataset_description(dataset_name)
        job_name = self._generate_job_name()
        job_description = f"Job restricted to custom runner in workspace {workspace_name}"

        allure.attach(
            f"Workspace: {workspace_name}\nDataset: {dataset_name}\nJob: {job_name}\nRunner: {config.USERNAME_SECONDARY}",
            name="Custom Job Runner Data",
            attachment_type=allure.attachment_type.TEXT,
        )

        with allure.step("Primary user creates workspace with specific collaborator runners"):
            workspace_page_primary.create_workspace_flow(
                workspace_name,
                workspace_description,
                members=[config.USERNAME_SECONDARY],
                specific_collaborators_for_runner=[config.USERNAME_SECONDARY],
            )

        with allure.step("Primary user uploads dataset and shares with workspace"):
            dataset_page.open_datasets_section()
            dataset_page.create_dataset_via_local_upload(
                schema_path=self.schema_path,
                data_path=self.data_path,
                dataset_name=dataset_name,
                dataset_description=dataset_description,
                wait_timeout=60000,
            )
            dataset_page.share_dataset_with_workspace(dataset_name, workspace_name, rows_per_page=100)

        with allure.step("Primary user creates job with custom runner permissions"):
            workspace_page_primary.navigate_to_workspaces()
            workspace_page_primary.open_workspace_by_name(workspace_name)
            jobs_page_primary.open_jobs_tab()
            jobs_page_primary.click_new_job()
            jobs_page_primary.fill_job_name(job_name)
            jobs_page_primary.fill_job_description(job_description)
            jobs_page_primary.save_job()
            jobs_page_primary.open_query_tab()
            dataset_definition = jobs_page_primary.copy_dataset_definition(dataset_name)
            jobs_page_primary.inject_dataset_definition(dataset_definition)
            jobs_page_primary.submit_job_for_review()

        with allure.step("Secondary user approves the job"):
            notifications_secondary.open_panel()
            notifications_secondary.verify_job_review_notification(job_name)
            notifications_secondary.open_job_review_from_notification(job_name)
            jobs_page_secondary.approve_job_review(comment="Ready to run as designated runner.")

        with allure.step("Primary user cannot run job due to custom runner restriction"):
            workspace_page_primary.navigate_to_workspaces()
            workspace_page_primary.open_workspace_by_name(workspace_name)
            jobs_page_primary.open_jobs_tab()
            jobs_page_primary.set_jobs_rows_per_page(rows=100)
            jobs_page_primary.open_job_from_list(job_name)
            jobs_page_primary.open_query_tab()
            jobs_page_primary.verify_run_job_action_disabled()

        with allure.step("Secondary user navigates to job and runs it"):
            workspace_page_secondary.navigate_to_workspaces()
            workspace_page_secondary.open_workspace_by_name(workspace_name)
            jobs_page_secondary.open_jobs_tab()
            jobs_page_secondary.set_jobs_rows_per_page(rows=100)
            jobs_page_secondary.open_job_from_list(job_name)
            jobs_page_secondary.open_query_tab()
            jobs_page_secondary.verify_run_job_action_enabled()
            jobs_page_secondary.run_job()
            jobs_page_secondary.cancel_job()

        with allure.step("Capture job execution result screenshot"):
            screenshot = secondary_authenticated_page.screenshot(full_page=True)
            allure.attach(
                screenshot,
                name="Custom Runner Job Execution",
                attachment_type=allure.attachment_type.PNG,
            )
