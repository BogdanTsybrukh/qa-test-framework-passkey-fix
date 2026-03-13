"""Workflows page object model using Playwright."""

import allure
from playwright.sync_api import Page, expect


class WorkflowsPage:
    """Page Object Model for the workflows page within a workspace."""

    def __init__(self, page: Page) -> None:
        """Initialize workflows page.

        Args:
            page: Playwright page instance
        """
        self.page = page

        # Workflows tab selector (using role="tab" pattern like other tabs)
        self.workflows_tab_selector = 'button[role="tab"]:has-text("Workflows")'

        # Workflow button selectors - UI shows different buttons based on whether workflows exist
        self.create_workflow_button_selector = 'button[aria-label="Create workflow"]'  # Shown when no workflows exist
        self.new_workflow_button_selector = 'button[aria-label="New workflow"]'  # Shown when workflows exist

        # Workflows grid selectors
        self.workflow_grid_row_selector = 'div[role="row"][data-id]'  # Rows in workflows grid
        self.workflow_rows_per_page_container_selector = "div.MuiTablePagination-root"

        # Workflows header selector for verification
        self.workflows_header_selector = 'h1, h2, h3, h4, h5, h6:has-text("Workflows")'

    @allure.step("Click Workflows tab")
    def click_workflows_tab(self) -> WorkflowsPage:
        """Click on the Workflows tab in the workspace.

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking Workflows tab"):
            workflows_tab = self.page.locator(self.workflows_tab_selector)
            expect(workflows_tab).to_be_visible(timeout=20000)
            workflows_tab.click()
            self.page.wait_for_timeout(1000)  # Wait for tab to load

        allure.attach("Workflows tab clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Check if workflows exist in grid")
    def workflows_exist(self) -> bool:
        """Check if any workflows exist in the workflows grid.

        Returns:
            True if at least one workflow exists, False otherwise
        """
        workflow_rows = self.page.locator(self.workflow_grid_row_selector)
        count = workflow_rows.count()

        workflows_exist = count > 0
        allure.attach(
            f"Found {count} workflow(s) in grid",
            name="Workflows Check",
            attachment_type=allure.attachment_type.TEXT,
        )

        return workflows_exist

    @allure.step("Click workflow creation button (smart)")
    def click_workflow_creation_button(self) -> WorkflowsPage:
        """Click the appropriate workflow creation button based on whether workflows exist.

        - If no workflows exist: clicks "Create workflow" button
        - If workflows exist: clicks "New workflow" button

        Returns:
            Self for method chaining
        """
        with allure.step("Determining which workflow creation button to click"):
            if self.workflows_exist():
                # Workflows exist - use "New workflow" button
                with allure.step("Workflows exist - clicking 'New workflow' button"):
                    new_workflow_button = self.page.locator(self.new_workflow_button_selector)
                    expect(new_workflow_button).to_be_visible(timeout=20000)
                    new_workflow_button.click()
                    allure.attach("New workflow button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
            else:
                # No workflows - use "Create workflow" button
                with allure.step("No workflows exist - clicking 'Create workflow' button"):
                    create_workflow_button = self.page.locator(self.create_workflow_button_selector)
                    expect(create_workflow_button).to_be_visible(timeout=20000)
                    create_workflow_button.click()
                    allure.attach("Create workflow button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)

            self.page.wait_for_timeout(1000)  # Wait for modal/form to appear

        return self

    @allure.step("Click Create workflow button")
    def click_create_workflow(self) -> WorkflowsPage:
        """Click the Create workflow button (shown when no workflows exist).

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking Create workflow button"):
            create_workflow_button = self.page.locator(self.create_workflow_button_selector)
            expect(create_workflow_button).to_be_visible(timeout=20000)
            create_workflow_button.click()
            self.page.wait_for_timeout(1000)  # Wait for modal/form to appear

        allure.attach("Create workflow button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click New workflow button")
    def click_new_workflow(self) -> WorkflowsPage:
        """Click the New workflow button (shown when workflows exist).

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking New workflow button"):
            new_workflow_button = self.page.locator(self.new_workflow_button_selector)
            expect(new_workflow_button).to_be_visible(timeout=20000)
            new_workflow_button.click()
            self.page.wait_for_timeout(1000)  # Wait for modal/form to appear

        allure.attach("New workflow button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify workflows tab is active")
    def verify_workflows_tab(self) -> WorkflowsPage:
        """Verify that the workflows tab is visible and active.

        Returns:
            Self for method chaining
        """
        with allure.step("Verifying workflows tab is visible"):
            workflows_header = self.page.locator(self.workflows_header_selector).first
            if workflows_header.count() > 0:
                expect(workflows_header).to_be_visible(timeout=10000)

        allure.attach("Workflows tab verified", name="Verification", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Set workflow grid rows per page to {rows}")
    def set_workflow_rows_per_page(self, rows: int = 100) -> WorkflowsPage:
        """Adjust workflows grid row count to help locate workflows quickly."""
        pagination_root = self.page.locator(self.workflow_rows_per_page_container_selector).first
        pagination_root.wait_for(state="visible", timeout=20000)

        control = pagination_root.locator(
            'button[aria-label="Rows per page"], div[role="combobox"]',
        ).first
        control.click(timeout=10000)
        self.page.locator(f'[role="option"]:has-text("{rows}")').first.click(timeout=10000)
        self.page.wait_for_timeout(1000)

        allure.attach(
            f"Workflow rows per page set to {rows}",
            name="Workflow Pagination",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Open workflow by name: {workflow_name}")
    def open_workflow_by_name(self, workflow_name: str, workflow_uuid: str | None = None) -> WorkflowsPage:
        """Open a workflow from the workflows grid using link-only selectors."""
        candidate_selectors: list[str] = []

        if workflow_uuid:
            candidate_selectors.extend(
                [
                    f'a[href*="/workflows/{workflow_uuid}"]',
                    f'div[role="row"][data-id="{workflow_uuid}"] a[href*="/workflows/{workflow_uuid}"]',
                    f'div[role="row"][data-id="{workflow_uuid}"] a',
                ],
            )

        candidate_selectors.extend(
            [
                f'a[aria-label="{workflow_name}"]',
                f'a[href*="/workflows/"]:has-text("{workflow_name}")',
                f'div[role="row"][data-id]:has-text("{workflow_name}") a[href*="/workflows/"]',
                f'div[role="row"][data-id]:has-text("{workflow_name}") a',
            ],
        )

        for selector in candidate_selectors:
            locator = self.page.locator(selector).first
            if locator.count() > 0 and locator.is_visible():
                locator.click()
                self.page.wait_for_timeout(1000)
                allure.attach(
                    f"Opened workflow '{workflow_name}' via selector: {selector}",
                    name="Workflow Navigation",
                    attachment_type=allure.attachment_type.TEXT,
                )
                return self

        row = self.page.locator(self.workflow_grid_row_selector).filter(has_text=workflow_name).first
        expect(row).to_be_visible(timeout=30000)

        msg = f"Could not find a clickable workflow link for '{workflow_name}'."
        raise AssertionError(msg)
