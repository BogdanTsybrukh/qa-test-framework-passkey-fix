"""Custom approval policy job review tests."""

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
@allure.feature("Custom Approval Policies")
@pytest.mark.regression
@pytest.mark.ui
class TestJobCustomApprovalPolicy:
    """Validate job submission and execution flow under custom approval policies."""

    schema_path = Path(__file__).resolve().parent.parent / "datasets" / "dataprovider" / "random_header.csv"
    data_path = Path(__file__).resolve().parent.parent / "datasets" / "dataprovider" / "random_data.csv"

    @staticmethod
    def _generate_job_name(prefix: str = "JOB_POLICY_CUSTOM_RUNNER") -> str:
        suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=5))
        return f"{prefix}-{suffix}"

    @allure.story("Submit and execute job after multi-user approval")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.sanity
    def test_job_runnable_after_custom_approval_review(
        self,
        authenticated_page: Page,
        secondary_authenticated_page: Page,
    ) -> None:
        """Ensure jobs gated by custom approval policies are runnable once thresholds are met."""
        config = Config()

        if config.USERNAME_SECONDARY is None:
            pytest.skip("test requires USERNAME_SECONDARY to be set.")

        workspace_page_primary = WorkspacePage(authenticated_page)
        dataset_page = DatasetPage(authenticated_page)
        jobs_page_primary = JobsPage(authenticated_page)

        notifications_secondary = NotificationsPanel(secondary_authenticated_page)
        jobs_page_secondary = JobsPage(secondary_authenticated_page)

        workspace_name = WorkspacePage.generate_workspace_name()
        workspace_description = f"Custom approval policy workspace - {workspace_name}"
        dataset_name = DatasetPage.generate_dataset_name(prefix="CUSTOM_RUNNER_DATA")
        dataset_description = DatasetPage.build_dataset_description(dataset_name)
        job_name = self._generate_job_name()
        job_description = f"Job requiring custom approvals in workspace {workspace_name}"

        custom_groups = [
            {
                "name": "Group B",
                "members": [config.USERNAME, config.USERNAME_SECONDARY],
                "minimum_approvals": 2,
            },
        ]

        allure.attach(
            f"Workspace: {workspace_name}\nDataset: {dataset_name}\nJob: {job_name}\nCollaborator: {config.USERNAME_SECONDARY}",
            name="Custom Approval Test Data",
            attachment_type=allure.attachment_type.TEXT,
        )

        with allure.step("Primary user creates workspace with custom approval policy"):
            workspace_page_primary.create_workspace_flow(
                workspace_name,
                workspace_description,
                members=[config.USERNAME_SECONDARY],
                custom_approval_groups=custom_groups,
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

        with allure.step("Verify dataset visible within workspace"):
            workspace_page_primary.navigate_to_workspaces()
            workspace_page_primary.open_workspace_by_name(workspace_name)
            workspace_page_primary.open_datasets_tab()
            workspace_page_primary.verify_dataset_in_workspace(dataset_name, timeout=60000)

        with allure.step("Primary user creates job draft and configures query"):
            jobs_page_primary.open_jobs_tab()
            jobs_page_primary.click_new_job()
            jobs_page_primary.fill_job_name(job_name)
            jobs_page_primary.fill_job_description(job_description)
            jobs_page_primary.save_job()
            jobs_page_primary.open_query_tab()
            jobs_page_primary.open_starter_scripts_menu()
            jobs_page_primary.select_starter_script("Python with PySpark")
            jobs_page_primary.confirm_starter_script()
            dataset_definition = jobs_page_primary.copy_dataset_definition(dataset_name)
            jobs_page_primary.inject_dataset_definition(dataset_definition)

        with allure.step("Primary user submits job for custom approval"):
            jobs_page_primary.submit_job_for_review()
            jobs_page_primary.verify_approval_group_status("Group B", "0/2", timeout=60000)

        with allure.step("Secondary user reviews notification and approves job"):
            notifications_secondary.open_panel()
            notifications_secondary.verify_job_review_notification(job_name)
            notifications_secondary.open_job_review_from_notification(job_name)
            jobs_page_secondary.approve_job_review(comment="Approved for execution.")
            jobs_page_secondary.verify_approval_group_status("Group B", "2/2", timeout=120000)
            jobs_page_secondary.verify_run_job_action_enabled()

        with allure.step("Primary user observes approvals and runs job"):
            jobs_page_primary.verify_approval_group_status("Group B", "2/2", timeout=120000)
            jobs_page_primary.verify_run_job_action_enabled()
            jobs_page_primary.run_job()
            jobs_page_primary.cancel_job()

        screenshot = authenticated_page.screenshot(full_page=True)
        allure.attach(
            screenshot,
            name="Custom Approval Job Initiated",
            attachment_type=allure.attachment_type.PNG,
        )
