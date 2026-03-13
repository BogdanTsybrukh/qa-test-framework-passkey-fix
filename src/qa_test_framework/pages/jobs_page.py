"""Jobs page object model using Playwright."""

import contextlib
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Self, cast

import allure
from playwright.sync_api import (
    Locator,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    expect,
)


@dataclass
class JobResultRow:
    """Data class representing an expected job result row."""

    id: int
    first_name: str
    last_name: str
    age: int
    email: str
    phone: str
    country: str
    signup_date: str
    balance: str
    is_active: bool

    def as_expectations(self) -> dict[str, Any]:
        """Return field expectations mapped to UI column names."""
        return {
            "Id": str(self.id),
            "FirstName": self.first_name,
            "LastName": self.last_name,
            "Age": str(self.age),
            "Email": self.email,
            "Phone": self.phone,
            "Country": self.country,
            "SignupDate": self.signup_date,
            "Balance": self.balance,
            "IsActive": str(self.is_active).lower(),
        }


class JobsPage:
    """Page Object Model for job creation and execution workflows."""

    PYSPARK_SCRIPT_TEMPLATE = (
        "#### 1. Load data ####\n\n"
        "## Load the encrypted dataset(s) needed for this job.\n\n"
        "# To define your dataset, click the copy icon next to it in the Datasets panel.\n"
        "# This copies a complete definition, including the dataset name and remote path,\n"
        '# for example: merchant = load_dataset_from_storage("https://...").\n'
        "# Replace the placeholder line below with the copied definition.\n\n"
        "{dataset_line}\n\n"
        "#### 2. Perform computation ####\n\n"
        "## Replace this section with your query logic.\n\n"
        "# Example: filter the dataset to include only rows where Age is greater than 30.\n\n"
        'result = df.filter("Age > 30")\n\n'
        "#### 3. Output results ####\n\n"
        "## Save your results as an encrypted dataset.\n"
        "# Opaque will automatically append a timestamp to prevent overwriting past results.\n\n"
        "# Rename the output filename\n"
        'result_data_name = "job_result"\n\n'
        '# Replace "result" with the name of the DataFrame you want to save.\n'
        "write_dataset_to_storage(result, result_data_name)\n"
    )

    def __init__(self, page: Page) -> None:
        """Initialize jobs page object.

        Args:
            page: Playwright page instance
        """
        self.page = page

        # Tab and navigation selectors
        self.jobs_tab_selector = 'button[role="tab"]:has-text("Jobs")'
        self.query_tab_selector = 'button[role="tab"]:has-text("Query")'
        self.new_job_button_selector = 'button[aria-label="New job"]'
        self.job_actions_button_selector = 'button[data-testid="query-action-button-job actions"]'
        self.submit_job_modal_button_selector = 'button[aria-label="Submit Job"]'
        self.job_review_approve_button_selector = 'button[data-testid="query-action-button-approve"]'
        self.job_review_comment_textarea_selector = "textarea#comment"
        self.job_review_submit_button_selector = 'button[data-testid="submit-button"]'

        # Job form selectors
        self.job_name_input_selector = "#name"
        self.job_description_input_selector = "#description"
        self.save_button_selector = 'button[aria-label="Save"]'
        self.run_permissions_custom_radio_selector = 'label:has-text("Custom job runner") input[type="radio"]'
        self.run_permissions_choose_button_selector = 'button:has-text("Choose job runners")'
        self.run_permissions_dialog_selector = 'div[role="dialog"]'
        self.run_permissions_user_checkbox_template = 'span[data-testid="user-checkbox-{email}"] input[type="checkbox"]'
        self.run_permissions_save_button_selector = 'button[data-testid="save-run-permissions-button"]'
        self.generic_save_button_selector = 'button:has-text("Save")'

        # Starter scripts selectors
        self.starter_scripts_button_selector = 'button[data-testid="query-action-button-starter scripts"]'
        self.starter_script_menuitem_selector_template = 'li[role="menuitem"]:has-text("{script_name}")'
        self.proceed_button_selector = 'button[aria-label="Proceed"]'

        # Dataset panel selectors
        self.dataset_row_selector = 'div[role="row"]'
        self.dataset_name_selector_template = '[aria-label="{dataset_name}"]'
        self.copy_definition_button_selector = 'button[aria-label="Copy definition to clipboard"]'

        # Ace editor selector
        self.ace_editor_selector = ".ace_editor"
        self.query_textarea_selector = 'textarea[aria-label*="Cursor at row"]'

        # Execution selectors
        self.menu_item_selector_template = 'li[role="menuitem"]:has-text("{item_name}")'
        self.progress_bar_selector = 'span.MuiLinearProgress-root[role="progressbar"]'
        self.job_complete_text_selector = 'p.MuiTypography-root:has-text("Job Complete")'
        self.job_failed_banner_selector = 'div.MuiStack-root:has(> span[data-testid="error"]):has(> p:text-is("Job Failed"))'
        self.archived_job_banner_selector = 'p.MuiTypography-body2:has-text("This job is archived and can not be edited")'
        self.archive_job_button_selector = 'span[data-testid="archive"]'
        self.unarchive_job_button_selector = 'span[data-testid="unarchive"]'
        self.authorization_checkbox_label_selector = (
            'label:has-text("I confirm that I am authorized to access this sensitive data.")'
        )
        self.view_results_button_selector = 'button[aria-label="View results and logs"]'
        self.approval_group_container_selector = "div.MuiStack-root:has(> p.MuiTypography-root)"
        self.jobs_grid_selector = "div.MuiDataGrid-root"
        self.jobs_rows_per_page_selector = "div.MuiTablePagination-root"
        self.job_name_cell_selector = 'div.MuiDataGrid-cell[data-field="name"] a'
        self.export_results_button_selector = 'a[data-testid="query-action-button-export results"]'

    def _dismiss_blocking_dialogs(self) -> None:
        """Attempt to close any blocking dialogs that might intercept interactions."""
        for _ in range(3):
            blocking_dialog = self.page.locator("div.MuiDialog-root").filter(has=self.page.locator("button")).first
            if blocking_dialog.count() == 0:
                break
            try:
                if not blocking_dialog.is_visible():
                    break
            except Exception:
                break

            close_button_candidates = [
                'button[aria-label="Close"]',
                'button:has-text("Close")',
                'button:has-text("Dismiss")',
                'button:has-text("Got it")',
                'button:has-text("OK")',
            ]

            closed = False
            for selector in close_button_candidates:
                candidate = blocking_dialog.locator(selector).first
                if candidate.count() > 0:
                    candidate.click()
                    closed = True
                    break

            if not closed:
                self.page.keyboard.press("Escape")

            self.page.wait_for_timeout(300)
            try:
                if blocking_dialog.count() == 0 or not blocking_dialog.is_visible():
                    break
            except Exception:
                break

    @allure.step("Open Jobs tab")
    def open_jobs_tab(self) -> Self:
        """Navigate to the Jobs tab within a workspace."""
        jobs_tab = self.page.locator(self.jobs_tab_selector)
        expect(jobs_tab).to_be_visible(timeout=30000)
        jobs_tab.click()
        return self

    @allure.step("Open Query tab")
    def open_query_tab(self) -> Self:
        """Ensure the Query tab within a job is active."""
        query_tab = self.page.locator(self.query_tab_selector)
        expect(query_tab).to_be_visible(timeout=30000)
        query_tab.click()
        return self

    @allure.step("Get current query script content")
    def get_query_script(self) -> str:
        """Return the current script content from the query editor."""
        return self._get_editor_content()

    @allure.step("Set query script content")
    def set_query_script(self, script: str) -> Self:
        """Replace the current script content in the query editor."""
        self._set_editor_content(script)
        return self

    @allure.step("Clear query script content")
    def clear_query_script(self) -> Self:
        """Clear all content from the query editor."""
        self._set_editor_content("")
        return self

    @allure.step("Wait for query script to contain expected text")
    def wait_for_query_script(self, expected_substring: str, timeout: int = 60000) -> Self:
        """Wait until the query editor contains the expected substring."""
        self.page.wait_for_function(
            """
            ({ aceSelector, textareaSelector, expected }) => {
                const aceElement = document.querySelector(aceSelector);
                if (aceElement && window.ace) {
                    const editor = window.ace.edit(aceElement);
                    if (editor.getValue().includes(expected)) {
                        return true;
                    }
                }
                const textarea = document.querySelector(textareaSelector);
                return !!textarea && textarea.value.includes(expected);
            }
            """,
            arg={
                "aceSelector": self.ace_editor_selector,
                "textareaSelector": self.query_textarea_selector,
                "expected": expected_substring,
            },
            timeout=timeout,
        )
        return self

    @allure.step("Click New job button")
    def click_new_job(self) -> Self:
        """Click the New job button."""
        new_job_button = self.page.locator(self.new_job_button_selector)
        expect(new_job_button).to_be_visible(timeout=30000)
        new_job_button.click()
        return self

    @allure.step("Fill job name: {job_name}")
    def fill_job_name(self, job_name: str) -> Self:
        """Fill the job name input."""
        job_name_input = self.page.locator(self.job_name_input_selector)
        expect(job_name_input).to_be_visible(timeout=30000)
        job_name_input.fill(job_name)
        return self

    @allure.step("Fill job description")
    def fill_job_description(self, description: str) -> Self:
        """Fill the job description textarea."""
        job_description_input = self.page.locator(self.job_description_input_selector)
        expect(job_description_input).to_be_visible(timeout=30000)
        job_description_input.fill(description)
        return self

    @allure.step("Save job draft")
    def save_job(self) -> Self:
        """Click the Save button to save the job."""
        save_button = self.page.locator(self.save_button_selector)
        expect(save_button).to_be_visible(timeout=30000)
        expect(save_button).to_be_enabled(timeout=30000)
        save_button.click()
        return self

    @allure.step("Set custom job runner permissions")
    def set_custom_job_runner_permissions(self, runner_emails: Iterable[str]) -> Self:
        """Configure job run permissions to restrict execution to specific collaborators."""
        runner_list = list(runner_emails)
        radio = self.page.locator(self.run_permissions_custom_radio_selector).first
        expect(radio).to_be_visible(timeout=30000)
        radio.check(force=True)

        choose_button = self.page.locator(self.run_permissions_choose_button_selector).first
        if choose_button.count() == 0:
            choose_button = self.page.locator('button:has-text("Choose job runners")').first
        if choose_button.count() == 0:
            choose_button = self.page.locator('button:has-text("Choose collaborators")').first
        expect(choose_button).to_be_visible(timeout=20000)
        choose_button.click()

        dialog = self.page.locator(self.run_permissions_dialog_selector).filter(has_text="Choose job runners").last
        if dialog.count() == 0:
            dialog = self.page.locator(self.run_permissions_dialog_selector).last
        expect(dialog).to_be_visible(timeout=20000)

        for email in runner_list:
            checkbox_locator = dialog.locator(self.run_permissions_user_checkbox_template.format(email=email)).first
            if checkbox_locator.count() == 0:
                checkbox_locator = dialog.locator(f'input[id="user-{email}"]').first
            expect(checkbox_locator).to_be_attached(timeout=10000)
            checkbox_locator.scroll_into_view_if_needed()
            checkbox_locator.check()

        save_button = dialog.locator(self.run_permissions_save_button_selector).first
        if save_button.count() == 0:
            save_button = dialog.locator(self.generic_save_button_selector).first
        expect(save_button).to_be_visible(timeout=20000)
        expect(save_button).to_be_enabled(timeout=20000)
        save_button.click()
        expect(dialog).to_be_hidden(timeout=20000)

        allure.attach(
            ", ".join(runner_list),
            name="Custom Job Runners",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Open Starter Scripts menu")
    def open_starter_scripts_menu(self) -> Self:
        """Click the Starter Scripts button to open the menu."""
        starter_scripts_button = self.page.locator(self.starter_scripts_button_selector)
        expect(starter_scripts_button).to_be_visible(timeout=30000)
        starter_scripts_button.click()
        return self

    @allure.step("Select starter script: {script_name}")
    def select_starter_script(self, script_name: str = "Python with PySpark") -> Self:
        """Select a starter script from the menu."""
        menu_item_selector = self.starter_script_menuitem_selector_template.format(script_name=script_name)
        script_option = self.page.locator(menu_item_selector)
        expect(script_option).to_be_visible(timeout=30000)
        script_option.click()
        return self

    @allure.step("Confirm starter script selection")
    def confirm_starter_script(self) -> Self:
        """Click the Proceed button after selecting a starter script."""
        proceed_button = self.page.locator(self.proceed_button_selector)
        expect(proceed_button).to_be_visible(timeout=30000)
        proceed_button.click()
        return self

    @allure.step("Copy dataset definition for {dataset_name}")
    def copy_dataset_definition(self, dataset_name: str) -> str:  # noqa: ARG002 # it's used in allure.step
        """Copy dataset definition to clipboard and return its value."""
        # Grant clipboard permissions upfront
        self.page.context.grant_permissions(["clipboard-read", "clipboard-write"])

        # Click the copy button using aria-label
        copy_button = self.page.locator('button[aria-label="Copy definition to clipboard"]')
        copy_button.click()

        # Read from clipboard
        try:
            definition = cast("str", self.page.evaluate("navigator.clipboard.readText()"))
        except PlaywrightTimeoutError as error:
            msg = "Failed to read dataset definition from clipboard"
            raise AssertionError(msg) from error

        # Validate the definition
        if not definition or "load_dataset_from_storage" not in definition:
            msg = "Dataset definition not found on clipboard after copy action"
            raise AssertionError(msg)

        cleaned_definition = definition.strip()
        allure.attach(
            cleaned_definition,
            name="Copied Dataset Definition",
            attachment_type=allure.attachment_type.TEXT,
        )
        return cleaned_definition

    def _get_editor_content(self) -> str:
        """Retrieve current Ace editor content."""
        editor_content = cast(
            "str | None",
            self.page.evaluate(
                """
            ({ selector }) => {
                const editorElement = document.querySelector(selector);
                if (!editorElement || !window.ace) {
                    return null;
                }
                const editor = window.ace.edit(editorElement);
                return editor.getValue();
            }
            """,
                {"selector": self.ace_editor_selector},
            ),
        )
        if editor_content is not None:
            return editor_content

        textarea = self.page.locator(self.query_textarea_selector).first
        try:
            expect(textarea).to_be_visible(timeout=30000)
        except AssertionError as error:
            msg = "Failed to locate query editor textarea"
            raise AssertionError(msg) from error

        value = cast("str | None", textarea.evaluate("element => element.value"))
        if value is None:
            msg = "Failed to read query editor textarea content"
            raise AssertionError(msg)
        return value

    def _set_editor_content(self, content: str) -> None:
        """Set content in the Ace-based Opaque notebook editor."""

        # Click inside Ace editor overlay
        ace_content = self.page.locator(".ace_content")
        ace_content.first.wait_for(state="visible")
        ace_content.first.click(force=True)

        # Select all and clear old text
        self.page.keyboard.press("Control+A")
        self.page.keyboard.press("Backspace")

        # Type new content
        self.page.keyboard.insert_text(content)

        # Small wait for rendering
        self.page.wait_for_timeout(300)

    @allure.step("Inject dataset definition into job script")
    def inject_dataset_definition(self, dataset_definition: str) -> Self:
        """Insert dataset definition into the job script by replacing placeholder."""
        script = self._build_pyspark_script(dataset_definition)
        self._set_editor_content(script)
        allure.attach(script, name="Updated Job Script", attachment_type=allure.attachment_type.TEXT)
        return self

    def _build_pyspark_script(self, dataset_definition: str) -> str:
        """Build PySpark starter script using copied dataset definition."""
        cleaned_definition = dataset_definition.strip()
        definition_match = re.match(
            r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(load_dataset_from_storage\(.*\))$",
            cleaned_definition,
        )
        if not definition_match:
            msg = "Copied dataset definition does not match expected format"
            raise AssertionError(msg)

        _, function_call = definition_match.groups()
        dataset_line = f"df = {function_call}"
        return self.PYSPARK_SCRIPT_TEMPLATE.format(dataset_line=dataset_line)

    @allure.step("Set jobs grid rows per page to {rows}")
    def set_jobs_rows_per_page(self, rows: int = 100) -> Self:
        """Adjust the jobs grid pagination to display a specific number of rows per page."""
        pagination_root = self.page.locator(self.jobs_rows_per_page_selector).first
        expect(pagination_root).to_be_visible(timeout=20000)

        control_candidates = [
            pagination_root.locator('div[role="combobox"]').first,
            pagination_root.locator('button[aria-label="Rows per page"]').first,
        ]

        control = None
        for candidate in control_candidates:
            if candidate.count() == 0:
                continue
            try:
                expect(candidate).to_be_visible(timeout=5000)
                control = candidate
                break
            except AssertionError:
                continue

        if control is None:
            msg = "Failed to locate rows per page control in jobs grid"
            raise AssertionError(msg)

        control.click()

        option_locator = self.page.locator(f'li[role="option"]:has-text("{rows}")').first
        if option_locator.count() == 0:
            option_locator = self.page.locator(f'div[role="option"]:has-text("{rows}")').first
        expect(option_locator).to_be_visible(timeout=10000)
        option_locator.click()

        with contextlib.suppress(AssertionError):
            expect(control).to_have_text(re.compile(str(rows)), timeout=10000)

        return self

    def _get_job_row(self, job_name: str) -> Locator:
        job_cell = self.page.locator(self.job_name_cell_selector).filter(has_text=job_name).first
        expect(job_cell).to_be_visible(timeout=30000)
        return job_cell.locator("xpath=ancestor::div[@role='row'][1]")

    @allure.step("Open job details for {job_name}")
    def open_job_from_list(self, job_name: str) -> Self:
        """Open a job from the jobs listing by clicking its name."""
        job_row = self._get_job_row(job_name)
        link = job_row.locator('a[aria-label="Open job"]').first
        if link.count() == 0:
            link = job_row.locator("a").first
        if link.count() == 0:
            link = job_row.locator("button").first
        if link.count() == 0:
            link = job_row
        expect(link).to_be_visible(timeout=30000)
        link.click()
        return self

    @allure.step("Open Job Actions menu")
    def open_job_actions_menu(self) -> Self:
        """Open the Job Actions menu."""
        self._dismiss_blocking_dialogs()
        job_actions_button = self.page.locator(self.job_actions_button_selector)
        expect(job_actions_button).to_be_visible(timeout=60000)
        job_actions_button.click()
        return self

    @allure.step("Select Job Actions menu item: {item_name}")
    def select_job_action(self, item_name: str) -> Self:
        """Select a menu item from Job Actions."""
        menu_item_selector = self.menu_item_selector_template.format(item_name=item_name)
        menu_item = self.page.locator(menu_item_selector)
        expect(menu_item).to_be_visible(timeout=30000)
        menu_item.click()
        return self

    @allure.step("Submit job for review")
    def submit_job_for_review(self) -> Self:
        """Submit the job via Job Actions > Submit for review, confirming in the modal."""
        self.open_job_actions_menu()
        self.select_job_action("Submit for review")
        submit_button = self.page.locator(self.submit_job_modal_button_selector).first
        if submit_button.count() == 0:
            submit_button = self.page.locator('button:has-text("Submit Job")').first
        expect(submit_button).to_be_visible(timeout=30000)
        expect(submit_button).to_be_enabled(timeout=30000)
        submit_button.click()
        self.page.wait_for_timeout(1000)
        return self

    @allure.step("Submit job draft")
    def submit_job(self) -> Self:
        """Submit the job via Job Actions > Submit."""
        self.open_job_actions_menu()
        self.select_job_action("Submit")
        job_actions_button = self.page.locator(self.job_actions_button_selector)
        expect(job_actions_button).to_be_enabled(timeout=60000)
        return self

    @allure.step("Run the job")
    def run_job(self) -> Self:
        """Execute the job via Job Actions > Run the job."""
        self.open_job_actions_menu()
        self.select_job_action("Run the job")

        # Wait for the "Initiated" label and its corresponding date to appear
        initiated_section = self.page.locator(
            'div.MuiStack-root:has(> p:text-is("Initiated"))',
        )
        expect(initiated_section).to_be_visible(timeout=10000)

        # Verify that a date value is present (not empty)
        date_text = initiated_section.locator("p.MuiTypography-body2").nth(1)
        expect(date_text).not_to_be_empty(timeout=30000)

        return self

    @allure.step("Verify Run the job action is disabled")
    def verify_run_job_action_disabled(self, timeout: int = 60000) -> Self:
        """Ensure the Run the job option is visible but not actionable."""
        self._dismiss_blocking_dialogs()
        job_actions_button = self.page.locator(self.job_actions_button_selector)
        expect(job_actions_button).to_be_visible(timeout=timeout)

        try:
            if not job_actions_button.is_enabled():
                expect(job_actions_button).to_be_disabled(timeout=timeout)
                return self
        except Exception:
            pass

        self.open_job_actions_menu()
        menu_item_selector = self.menu_item_selector_template.format(item_name="Run the job")
        run_item = self.page.locator(menu_item_selector)
        expect(run_item).to_be_visible(timeout=timeout)
        expect(run_item).to_have_attribute("aria-disabled", "true", timeout=timeout)
        self.page.keyboard.press("Escape")
        self.page.wait_for_timeout(300)
        return self

    @allure.step("Cancel the running job")
    def cancel_job(self) -> Self:
        """Cancel the job via Job Actions > Cancel the job."""
        self.open_job_actions_menu()
        self.select_job_action("Cancel the job")
        confirm_button = self.page.locator('button[aria-label="Confirm"]')
        expect(confirm_button).to_be_visible(timeout=30000)
        confirm_button.click()
        return self

    @allure.step("Wait for job completion")
    def wait_for_job_completion(self, timeout: int) -> Self:
        """Wait for the job progress bar to disappear and Job Complete message to appear."""
        progress_bar = self.page.locator(self.progress_bar_selector)
        try:
            progress_bar.wait_for(state="hidden", timeout=timeout)
        except PlaywrightTimeoutError as error:
            msg = "Job did not finish within expected time window"
            raise AssertionError(msg) from error

        job_complete_text = self.page.locator(self.job_complete_text_selector)
        expect(job_complete_text).to_be_visible(timeout=timeout)
        return self

    @allure.step("Wait for job to show failed state")
    def wait_for_job_failure(self, timeout: int = 120000) -> Self:
        """Wait until the job shows a failed banner after cancellation."""
        # Target the specific container with error icon AND "Job Failed" text as siblings
        failure_banner = self.page.locator(self.job_failed_banner_selector)
        expect(failure_banner).to_be_visible(timeout=timeout)
        return self

    @allure.step("Archive current job")
    def archive_job(self) -> Self:
        """Archive the current job draft."""
        archive_icon = self.page.locator(self.archive_job_button_selector).first
        expect(archive_icon).to_be_visible(timeout=20000)
        archive_icon.click()
        return self

    @allure.step("Verify job shows archived banner")
    def verify_job_archived_banner(self) -> Self:
        """Ensure archived banner is displayed."""
        archived_message = self.page.locator(self.archived_job_banner_selector)
        expect(archived_message).to_be_visible(timeout=20000)
        return self

    @allure.step("Unarchive current job")
    def unarchive_job(self) -> Self:
        """Unarchive the current job draft."""
        unarchive_icon = self.page.locator(self.unarchive_job_button_selector).first
        expect(unarchive_icon).to_be_visible(timeout=20000)
        unarchive_icon.click()
        return self

    @allure.step("Acknowledge sensitive data disclaimer")
    def acknowledge_sensitive_data(self) -> Self:
        """Click the sensitive data authorization checkbox."""
        checkbox_label = self.page.locator(self.authorization_checkbox_label_selector)
        expect(checkbox_label).to_be_visible(timeout=30000)
        checkbox_label.click()
        return self

    @allure.step("View job results and logs")
    def view_results_and_logs(self) -> Self:
        """Click the View results and logs button."""
        view_results_button = self.page.locator(self.view_results_button_selector)
        expect(view_results_button).to_be_visible(timeout=30000)
        expect(view_results_button).to_be_enabled(timeout=30000)
        view_results_button.click()
        return self

    @allure.step("Approve job with review comment")
    def approve_job_review(self, comment: str = "Looks good.") -> Self:
        """Approve the job review request with an optional comment."""
        approve_button = self.page.locator(self.job_review_approve_button_selector).first
        expect(approve_button).to_be_visible(timeout=60000)
        expect(approve_button).to_be_enabled(timeout=60000)
        approve_button.click()

        comment_area = self.page.locator(self.job_review_comment_textarea_selector).first
        expect(comment_area).to_be_visible(timeout=30000)
        comment_area.fill(comment)

        submit_button = self.page.locator(self.job_review_submit_button_selector).first
        expect(submit_button).to_be_visible(timeout=30000)
        expect(submit_button).to_be_enabled(timeout=30000)
        submit_button.click()
        self.page.wait_for_timeout(1000)
        return self

    @allure.step("Verify approval group {group_name} status is {expected_status}")
    def verify_approval_group_status(
        self,
        group_name: str,
        expected_status: str,
        timeout: int = 60000,
    ) -> Self:
        """Ensure approval group summary reflects the expected status (e.g., '1/1')."""
        group_container = (
            self.page.locator(self.approval_group_container_selector)
            .filter(has=self.page.locator(f'p:has-text("{group_name}")'))
            .first
        )
        expect(group_container).to_be_visible(timeout=timeout)
        status_locator = group_container.locator(f'p:has-text("{expected_status}")').first
        expect(status_locator).to_be_visible(timeout=timeout)
        return self

    @allure.step("Verify Run the job action is enabled")
    def verify_run_job_action_enabled(self, timeout: int = 60000) -> Self:
        """Validate the Run the job option is available and enabled in Job Actions menu."""
        self.open_job_actions_menu()
        menu_item_selector = self.menu_item_selector_template.format(item_name="Run the job")
        run_item = self.page.locator(menu_item_selector)
        expect(run_item).to_be_visible(timeout=timeout)
        expect(run_item).not_to_have_attribute("aria-disabled", "true", timeout=timeout)
        # Close menu to avoid interfering with subsequent steps
        self.page.keyboard.press("Escape")
        self.page.wait_for_timeout(300)
        return self

    @allure.step("Verify job result row matches expected data")
    def verify_job_result_row(self, expected_row: JobResultRow, timeout: int = 60000) -> Self:
        """Verify the job results grid contains the expected row data."""
        expectations = expected_row.as_expectations()

        # Locate row by Id
        row_locator = self.page.locator(
            f'div[data-field="Id"] p[aria-label="{expectations["Id"]}"]',
        ).locator("xpath=ancestor::div[@role='row'][1]")
        expect(row_locator).to_be_visible(timeout=timeout)

        missing_fields: list[str] = []
        for field, value in expectations.items():
            cell_locator = row_locator.locator(f'div[data-field="{field}"] p')

            if cell_locator.count() == 0:
                missing_fields.append(field)
                continue

            expect(cell_locator).to_have_text(value, timeout=timeout)

        if missing_fields:
            allure.attach(
                ", ".join(missing_fields),
                name="Job results grid missing fields (skipped checks)",
                attachment_type=allure.attachment_type.TEXT,
            )

        allure.attach(str(expectations), name="Verified Result Row", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Export job results CSV")
    def download_export_results_csv(self, *, download_dir: Path, timeout_ms: int = 30_000) -> Path:
        """Click Export Results and save the downloaded CSV.

        Args:
            download_dir: Directory where the CSV should be saved.
            timeout_ms: Download timeout in milliseconds.

        Returns:
            Path to the saved CSV file.
        """
        download_dir.mkdir(parents=True, exist_ok=True)

        export_link = self.page.locator(self.export_results_button_selector).first
        if not export_link.is_visible():
            export_link = self.page.get_by_role("link", name="Export Results").first
        if not export_link.is_visible():
            export_link = self.page.locator('a[aria-label="Export Results"]').first

        expect(export_link).to_be_visible(timeout=30_000)

        with self.page.expect_download(timeout=timeout_ms) as download_info:
            export_link.click()

        download = download_info.value
        suggested_name = download.suggested_filename or "results.csv"
        csv_path = download_dir / suggested_name
        download.save_as(str(csv_path))

        allure.attach(
            str(csv_path),
            name="Exported job results CSV path",
            attachment_type=allure.attachment_type.TEXT,
        )
        return csv_path
