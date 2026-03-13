"""Integrations page object model using Playwright."""

import contextlib
import re

import allure
from playwright.sync_api import Locator, Page, expect


class IntegrationsPage:
    """Page Object Model for the integrations management page."""

    def __init__(self, page: Page) -> None:
        """Initialize integrations page.

        Args:
            page: Playwright page instance
        """
        self.page = page

        # Tab and navigation selectors
        self.integrations_tab_selector = 'p.MuiListItemText-primary:has-text("Integrations")'
        self.integrations_header_selector = 'h1:has-text("Integrations")'

        # Main action buttons
        self.new_integration_button_selector = 'button[aria-label="New integration"]'

        # Integration type selectors
        self.data_connector_h5_selector = 'h5.MuiTypography-h5:has-text("Data connector")'
        self.llm_connector_selector = '[data-testid="selection-card-llm_connector"]'
        self.next_button_selector = 'button[aria-label="Next"]'

        # Azure AI Search Retriever selector
        self.azure_ai_retriever_selector = 'h5.MuiTypography-h5:has-text("Azure AI Search Retriever")'

        # OpenAI selector
        self.openai_selector = '[data-testid="selection-card-opaque.agent.openai_service.v1"]'

        # Form input selectors
        self.name_input_selector = "#assetConfigName"
        self.description_textarea_selector = "#assetConfigDescription"

        # API Key and Version selectors
        self.api_key_input_selector = 'input[placeholder*="API Key"], input[name*="apiKey"]'
        self.api_version_dropdown_selector = "#select-api_version"
        self.api_version_option_selector_template = 'li[role="option"]:has-text("{version}")'

        # OpenAI specific fields
        self.model_name_dropdown_selector = "#select-model_name"
        self.model_option_selector_template = 'li[role="option"]:has-text("{model}")'
        self.max_tokens_dropdown_selector = "#select-max_tokens"
        self.max_tokens_option_selector_template = 'li[role="option"]:has-text("{tokens}")'
        self.prompt_textarea_selector = 'textarea[placeholder="Enter context prompt"]'

        # Azure Search specific fields
        self.index_name_input_selector = 'input[placeholder="Enter Index Name"]'
        self.search_service_name_input_selector = 'input[placeholder="Enter Search Service Name"]'
        self.top_k_results_input_selector = 'input[placeholder="Enter number of results to return"]'
        self.record_filter_input_selector = 'input[placeholder="OData Filter expression"]'

        # Action buttons
        self.save_configuration_button_selector = 'button[aria-label="Save configuration"]'

        # Data grid verification selectors
        self.integration_name_link_selector_template = 'a[aria-label="{name}"]'
        self.integration_link_selector_template = 'a[aria-label="{integration_name}"]'  # For consistency with dataset pattern
        self.integration_description_selector_template = 'p[aria-label="{description}"]'
        self.integration_type_selector_template = 'p[aria-label="{type}"]'
        self.created_by_chip_selector_template = 'div[aria-label*="{name}"]'
        self.data_grid_row_selector = 'div.MuiDataGrid-row, div[role="row"]'
        self.integration_row_selector = 'div[role="row"]'  # For consistency with dataset pattern

        # Row actions
        self.three_dots_button_selector = 'span[data-testid="more_vert"]'
        self.delete_integration_button_selector = 'button[aria-label="Delete integration"]'
        self.delete_confirm_button_selector = 'button[aria-label="Delete"]'

        # Share with workspaces selectors
        self.share_with_workspaces_button_selector = 'button[aria-label="Share with workspaces"]'
        self.share_modal_share_button_selector = 'button[aria-label="SHARE"], button[aria-label="Share"]'
        self.share_anyway_button_selector = 'button[aria-label="Share Anyway"]'
        self.success_alert_selector = "div.MuiAlert-message"
        self.share_modal_close_button_selector = 'button[aria-label="Close"]'

        # Drawer/detail view selectors
        self.drawer_header_selector = "h2.MuiTypography-h2"
        self.drawer_name_selector = "p.MuiTypography-body1"
        self.drawer_description_selector = 'p.MuiTypography-body1:has-text("{description}")'

        # Drawer field verification selectors
        self.drawer_field_label_selector_template = "p.MuiTypography-body2"
        self.drawer_field_value_selector_template = "p.MuiTypography-body1"
        self.api_key_masked_selector = 'p:has-text("**********************")'
        self.lock_icon_selector = 'span[data-testid="lock"]'

        # Pagination selectors
        self.rows_per_page_container_selector = "div.MuiTablePagination-root"

    @allure.step("Click Integrations tab")
    def click_integrations_tab(self) -> IntegrationsPage:
        """Click on the Integrations tab.

        Waits for any open modals/drawers to close before clicking to avoid interception issues.

        Returns:
            Self for method chaining
        """
        with allure.step("Wait for any open modals/drawers to close"):
            # Wait for any Material-UI drawer/modal to close
            try:
                # Check for drawer/modal presence
                drawer = self.page.locator("div.MuiDrawer-root.MuiModal-root, div.MuiDialog-root")
                backdrop = self.page.locator("div.MuiBackdrop-root.MuiModal-backdrop")

                # If drawer or backdrop exists, wait for them to be hidden/detached
                if drawer.count() > 0 or backdrop.count() > 0:
                    # Try pressing Escape to close any open modals/drawers
                    self.page.keyboard.press("Escape")
                    self.page.wait_for_timeout(500)  # Wait for close animation

                    # Wait for drawer to be hidden or detached
                    if drawer.count() > 0:
                        with contextlib.suppress(Exception):
                            # Drawer might already be hidden or detached
                            drawer.first.wait_for(state="hidden", timeout=3000)

                    # Wait for backdrop to be hidden
                    if backdrop.count() > 0:
                        with contextlib.suppress(Exception):
                            # Backdrop might already be hidden
                            backdrop.first.wait_for(state="hidden", timeout=3000)

                    self.page.wait_for_timeout(300)  # Additional delay for animation completion
            except Exception:
                # No drawer/backdrop or already closed, continue
                pass

        with allure.step("Locating and clicking Integrations tab"):
            integrations_tab = self.page.locator(self.integrations_tab_selector)
            expect(integrations_tab).to_be_visible(timeout=20000)
            integrations_tab.click()

        allure.attach("Integrations tab clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify on Integrations tab")
    def verify_integrations_header(self) -> IntegrationsPage:
        """Verify that we're on the Integrations page by checking for the header.

        Returns:
            Self for method chaining
        """
        with allure.step("Verifying Integrations header is present"):
            integrations_header = self.page.locator(self.integrations_header_selector)
            expect(integrations_header).to_be_visible(timeout=10000)

        allure.attach("Verified on Integrations page", name="Verification", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Set integrations grid rows per page to {rows}")
    def set_integrations_rows_per_page(self, rows: int = 100) -> IntegrationsPage:
        """Adjust the integrations grid to display the requested number of rows per page.

        Args:
            rows: Number of rows per page (default 100)

        Returns:
            Self for method chaining
        """
        pagination_root = self.page.locator(self.rows_per_page_container_selector).first
        expect(pagination_root).to_be_visible(timeout=20000)

        potential_controls = [
            pagination_root.locator('div[role="combobox"]').first,
            pagination_root.locator('button[aria-label="Rows per page"]').first,
        ]

        control = None
        for candidate in potential_controls:
            if candidate.count() == 0:
                continue
            try:
                expect(candidate).to_be_visible(timeout=5000)
                control = candidate
                break
            except AssertionError:
                continue

        if control is None:
            msg = "Failed to locate rows per page control in integrations grid"
            raise AssertionError(msg)

        control.click()

        option_locator = self.page.locator(f'li[role="option"]:has-text("{rows}")').first
        if option_locator.count() == 0:
            option_locator = self.page.locator(f'div[role="option"]:has-text("{rows}")').first
        expect(option_locator).to_be_visible(timeout=10000)
        option_locator.click()

        with contextlib.suppress(AssertionError):
            expect(control).to_have_text(re.compile(str(rows)), timeout=10000)

        allure.attach(f"Rows per page set to {rows}", name="Integrations Pagination", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click New integration button")
    def click_new_integration(self) -> IntegrationsPage:
        """Click the New integration button.

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking New integration button"):
            new_integration_button = self.page.locator(self.new_integration_button_selector)
            expect(new_integration_button).to_be_visible(timeout=20000)
            new_integration_button.click()

        allure.attach("New integration button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click Data connector")
    def click_data_connector(self) -> IntegrationsPage:
        """Click on Data connector type.

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking Data connector"):
            data_connector = self.page.locator(self.data_connector_h5_selector)
            expect(data_connector).to_be_visible(timeout=10000)
            data_connector.click()

        allure.attach("Data connector selected", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click Next button")
    def click_next(self) -> IntegrationsPage:
        """Click the Next button.

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking Next button"):
            next_button = self.page.locator(self.next_button_selector)
            expect(next_button).to_be_visible(timeout=10000)
            next_button.click()

        allure.attach("Next button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click Azure AI Search Retriever")
    def click_azure_ai_retriever(self) -> IntegrationsPage:
        """Click on Azure AI Search Retriever option.

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking Azure AI Search Retriever"):
            azure_ai_retriever = self.page.locator(self.azure_ai_retriever_selector)
            expect(azure_ai_retriever).to_be_visible(timeout=10000)
            azure_ai_retriever.click()

        allure.attach("Azure AI Search Retriever selected", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click LLM connector")
    def click_llm_connector(self) -> IntegrationsPage:
        """Click on LLM connector type.

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking LLM connector"):
            llm_connector = self.page.locator(self.llm_connector_selector)
            expect(llm_connector).to_be_visible(timeout=10000)
            llm_connector.click()

        allure.attach("LLM connector selected", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click OpenAI")
    def click_openai(self) -> IntegrationsPage:
        """Click on OpenAI option.

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking OpenAI"):
            openai_card = self.page.locator(self.openai_selector)
            expect(openai_card).to_be_visible(timeout=10000)
            openai_card.click()

        allure.attach("OpenAI selected", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Select Model: {model}")
    def select_model(self, model: str) -> IntegrationsPage:
        """Select model from dropdown.

        Args:
            model: The model name to select (e.g., "gpt-4o")

        Returns:
            Self for method chaining
        """
        with allure.step(f"Selecting model: {model}"):
            dropdown = self.page.locator(self.model_name_dropdown_selector)
            expect(dropdown).to_be_visible(timeout=10000)
            dropdown.click()

            # Use exact text matching to avoid partial matches (e.g., "gpt-4o" vs "gpt-4o-mini")
            all_options = self.page.locator('li[role="option"]')
            option_count = all_options.count()
            option = None
            for i in range(option_count):
                current_option = all_options.nth(i)
                text_content = current_option.text_content()
                if text_content:
                    text_trimmed = text_content.strip()
                    # Match exact text or text that starts with the model followed by space
                    # Do NOT match if followed by dash (which would be a longer model name like "gpt-4o-mini")
                    if text_trimmed == model or text_trimmed.startswith(model + " "):
                        option = current_option
                        break

            assert option is not None, f"Model option '{model}' not found in dropdown"
            expect(option).to_be_visible(timeout=5000)
            option.click()

        allure.attach(model, name="Model Selected", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Select Max Tokens: {tokens}")
    def select_max_tokens(self, tokens: str) -> IntegrationsPage:
        """Select max tokens from dropdown.

        Args:
            tokens: The max tokens value to select (e.g., "4000")

        Returns:
            Self for method chaining
        """
        with allure.step(f"Selecting max tokens: {tokens}"):
            dropdown = self.page.locator(self.max_tokens_dropdown_selector)
            expect(dropdown).to_be_visible(timeout=10000)
            dropdown.click()

            # Use exact text matching - get all options and find exact match
            # This handles cases where option text might be "4000" or "4000 - Default"
            all_options = self.page.locator('li[role="option"]')
            option_count = all_options.count()
            option = None
            for i in range(option_count):
                current_option = all_options.nth(i)
                text_content = current_option.text_content()
                # Match if text starts with tokens followed by space/dash/end (handles "4000" and "4000 - Default")
                if text_content and (
                    text_content.strip().startswith(tokens + " ")
                    or text_content.strip() == tokens
                    or text_content.strip().startswith(tokens + "-")
                ):
                    # Prefer exact match, but also accept "tokens - Default" format
                    option = current_option
                    break

            assert option is not None, f"Max tokens option '{tokens}' not found in dropdown"
            expect(option).to_be_visible(timeout=5000)
            option.click()

        allure.attach(tokens, name="Max Tokens Selected", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Fill Prompt: {prompt}")
    def fill_prompt(self, prompt: str) -> IntegrationsPage:
        """Fill in the prompt textarea.

        Args:
            prompt: The prompt text

        Returns:
            Self for method chaining
        """
        with allure.step(f"Entering prompt: {prompt[:50]}..."):
            prompt_textarea = self.page.locator(self.prompt_textarea_selector)
            expect(prompt_textarea).to_be_visible(timeout=10000)
            prompt_textarea.fill(prompt)

        allure.attach(prompt, name="Prompt Entered", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Fill integration name: {name}")
    def fill_name(self, name: str) -> IntegrationsPage:
        """Fill in the integration name field.

        Args:
            name: The name for the integration

        Returns:
            Self for method chaining
        """
        with allure.step(f"Entering integration name: {name}"):
            name_input = self.page.locator(self.name_input_selector)
            expect(name_input).to_be_visible(timeout=10000)
            name_input.fill(name)

        allure.attach(name, name="Integration Name", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Fill integration description: {description}")
    def fill_description(self, description: str) -> IntegrationsPage:
        """Fill in the integration description field.

        Args:
            description: The description for the integration

        Returns:
            Self for method chaining
        """
        with allure.step(f"Entering integration description: {description}"):
            description_input = self.page.locator(self.description_textarea_selector)
            expect(description_input).to_be_visible(timeout=10000)
            description_input.fill(description)

        allure.attach(description, name="Integration Description", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Fill API Key: {api_key}")
    def fill_api_key(self, api_key: str) -> IntegrationsPage:
        """Fill in the API Key field.

        Args:
            api_key: The API key value

        Returns:
            Self for method chaining
        """
        with allure.step("Entering API Key"):
            api_key_input = self.page.locator(self.api_key_input_selector)
            expect(api_key_input).to_be_visible(timeout=10000)
            api_key_input.fill(api_key)

        allure.attach("API Key entered (hidden)", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Select API Version: {version}")
    def select_api_version(self, version: str) -> IntegrationsPage:
        """Select API version from dropdown.

        Args:
            version: The API version to select (e.g., "2024-05-01-preview")

        Returns:
            Self for method chaining
        """
        with allure.step(f"Selecting API version: {version}"):
            dropdown = self.page.locator(self.api_version_dropdown_selector)
            expect(dropdown).to_be_visible(timeout=10000)
            dropdown.click()

            option = self.page.locator(self.api_version_option_selector_template.format(version=version))
            expect(option).to_be_visible(timeout=5000)
            option.click()

        allure.attach(version, name="API Version Selected", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Fill Index Name: {index_name}")
    def fill_index_name(self, index_name: str) -> IntegrationsPage:
        """Fill in the Index Name field.

        Args:
            index_name: The index name value

        Returns:
            Self for method chaining
        """
        with allure.step(f"Entering Index Name: {index_name}"):
            index_name_input = self.page.locator(self.index_name_input_selector)
            expect(index_name_input).to_be_visible(timeout=10000)
            index_name_input.fill(index_name)

        allure.attach(index_name, name="Index Name", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Fill Search Service Name: {service_name}")
    def fill_search_service_name(self, service_name: str) -> IntegrationsPage:
        """Fill in the Search Service Name field.

        Args:
            service_name: The search service name value

        Returns:
            Self for method chaining
        """
        with allure.step(f"Entering Search Service Name: {service_name}"):
            service_name_input = self.page.locator(self.search_service_name_input_selector)
            expect(service_name_input).to_be_visible(timeout=10000)
            service_name_input.fill(service_name)

        allure.attach(service_name, name="Search Service Name", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click Save configuration button")
    def click_save_configuration(self) -> IntegrationsPage:
        """Click the Save configuration button.

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking Save configuration button"):
            save_button = self.page.locator(self.save_configuration_button_selector)
            expect(save_button).to_be_visible(timeout=10000)
            save_button.click()

        allure.attach("Save configuration button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify integration in grid: {integration_name}")
    def verify_integration_in_grid(self, integration_name: str, description: str, integration_type: str) -> IntegrationsPage:
        """Verify the integration appears in the data grid with correct details.

        Args:
            integration_name: The name of the integration
            description: The description of the integration
            integration_type: The type of the integration

        Returns:
            Self for method chaining
        """
        with allure.step(f"Verifying integration '{integration_name}' in grid"):
            # First, locate the row containing the integration name
            name_link = self.page.locator(self.integration_name_link_selector_template.format(name=integration_name))
            expect(name_link).to_be_visible(timeout=20000)

            # Get the parent row for scoped verification
            row = name_link.locator('xpath=ancestor::div[@role="row"]')

            # Verify description within this specific row
            description_element = row.locator(f'p[aria-label="{description}"]')
            expect(description_element).to_be_visible(timeout=10000)

            # Verify type within this specific row
            type_element = row.locator(f'p[aria-label="{integration_type}"]')
            expect(type_element).to_be_visible(timeout=10000)

        allure.attach(
            f"Name: {integration_name}\nDescription: {description}\nType: {integration_type}",
            name="Integration Grid Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Verify created by in grid")
    def verify_created_by_in_grid(self, integration_name: str, creator_name: str = "Okta User") -> IntegrationsPage:
        """Verify the created by chip in the grid.

        Args:
            integration_name: The name of the integration to find the row
            creator_name: The name of the creator

        Returns:
            Self for method chaining
        """
        with allure.step(f"Verifying created by: {creator_name}"):
            # Find the row by integration name
            name_link = self.page.locator(self.integration_name_link_selector_template.format(name=integration_name))
            row = name_link.locator('xpath=ancestor::div[@role="row"]')

            # Look for created by chip within this row
            created_by_chip = row.locator("div").filter(has_text=creator_name).first
            expect(created_by_chip).to_be_visible(timeout=10000)

        allure.attach(creator_name, name="Created By Verification", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify last update in grid")
    def verify_last_update_in_grid(self, integration_name: str) -> IntegrationsPage:
        """Verify the last update timestamp in the grid.

        Args:
            integration_name: The name of the integration to find the row

        Returns:
            Self for method chaining
        """
        with allure.step("Verifying last update timestamp"):
            # Find the row by integration name
            name_link = self.page.locator(self.integration_name_link_selector_template.format(name=integration_name))
            row = name_link.locator('xpath=ancestor::div[@role="row"]')

            # Look for timestamp within this row
            last_update = row.locator('div.MuiDataGrid-cell[data-field="updatedAt"] p')
            expect(last_update.first).to_be_visible(timeout=10000)
            timestamp_text = last_update.first.text_content()

        allure.attach(
            timestamp_text or "Timestamp found",
            name="Last Update Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Click three dots menu for integration")
    def click_three_dots_menu(self, integration_name: str) -> IntegrationsPage:
        """Click the three dots menu for a specific integration.

        This method finds the correct integration row by name, verifies it's the right one,
        and clicks the three dots menu button within that row.

        It waits for the integration to appear in the grid before attempting to locate it.

        Args:
            integration_name: The name of the integration

        Returns:
            Self for method chaining
        """
        with allure.step(f"Clicking three dots menu for integration: {integration_name}"):
            # Close any open drawers first to avoid confusion
            try:
                drawer = self.page.locator('div[role="presentation"]:has(h2.MuiTypography-h2)')
                if drawer.count() > 0 and drawer.first.is_visible(timeout=1000):
                    self.page.keyboard.press("Escape")
                    self.page.wait_for_timeout(300)
            except Exception:
                pass

            # Wait for integration to appear in the grid first
            integration_link_selector = self.integration_name_link_selector_template.format(name=integration_name)

            # Wait for at least one integration link with this name to be visible (with longer timeout)
            with allure.step(f"Waiting for integration '{integration_name}' to appear in grid"):
                name_link: Locator | None = self.page.locator(integration_link_selector).first
                assert name_link is not None
                expect(name_link).to_be_visible(timeout=30000)

            # Find all integration name links and verify we get the exact match
            all_name_links = self.page.locator(integration_link_selector)

            # Wait a moment for grid to fully render
            self.page.wait_for_timeout(500)

            name_link_count = all_name_links.count()

            # Find the specific link with exact text match (with increased timeout)
            name_link = None
            for i in range(name_link_count):
                try:
                    link = all_name_links.nth(i)
                    if link.is_visible(timeout=5000):  # Increased timeout from 1000 to 5000
                        link_text = link.text_content()
                        if link_text and link_text.strip() == integration_name:
                            name_link = link
                            break
                except Exception:
                    continue

            if name_link is None:
                # Fallback: wait for first visible link with longer timeout
                with allure.step("Waiting for integration link to be visible"):
                    expect(all_name_links.first).to_be_visible(timeout=30000)
                    name_link = all_name_links.first
                    actual_text = name_link.text_content()
                    assert actual_text is not None, "Integration link has no text content"
                    assert actual_text.strip() == integration_name, (
                        f"Could not find exact match for '{integration_name}'. Found: '{actual_text}'"
                    )

            # Verify we found the correct link
            expect(name_link).to_be_visible(timeout=30000)
            actual_name = name_link.text_content()
            assert actual_name is not None, "Integration link has no text content"
            assert actual_name.strip() == integration_name, (
                f"Found wrong integration. Expected '{integration_name}', found '{actual_name}'"
            )

            allure.attach(
                f"Found correct integration link: '{actual_name}'",
                name="Integration Link Found",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Navigate up to find the data grid row
            integration_row = name_link.locator('xpath=ancestor::div[@role="row"][1]')
            expect(integration_row).to_be_visible(timeout=10000)

            # Find the three dots button within this specific row
            three_dots = integration_row.locator(self.three_dots_button_selector).first
            expect(three_dots).to_be_visible(timeout=10000)
            three_dots.click()

            # Wait a moment for the drawer to appear
            self.page.wait_for_timeout(500)

        allure.attach(
            f"Three dots menu clicked for: {integration_name}",
            name="Action",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Delete integration: {integration_name}")
    def delete_integration(self, integration_name: str) -> IntegrationsPage:
        """Delete an integration by name.

        This method:
        1. Locates the integration in the grid by name
        2. Clicks the three dots menu to open the drawer
        3. Clicks the "Delete integration" button in the drawer
        4. Confirms the deletion
        5. Waits for the integration to be removed from the grid

        Args:
            integration_name: The name of the integration to delete

        Returns:
            Self for method chaining
        """
        with allure.step(f"Deleting integration: {integration_name}"):
            # Step 1: Locate integration in grid and click three dots menu (opens drawer)
            self.click_three_dots_menu(integration_name)

            # Wait for drawer to open
            self.page.wait_for_timeout(500)

            # Step 2: Click "Delete integration" button in the drawer
            delete_button = self.page.locator(self.delete_integration_button_selector)
            expect(delete_button).to_be_visible(timeout=10000)
            expect(delete_button).to_be_enabled(timeout=10000)
            delete_button.click()

            # Step 3: Confirm deletion in the confirmation modal
            # Wait for confirmation modal to appear
            self.page.wait_for_timeout(500)
            confirm_button = self.page.locator(self.delete_confirm_button_selector)
            expect(confirm_button).to_be_visible(timeout=10000)
            expect(confirm_button).to_be_enabled(timeout=10000)
            confirm_button.click()

            # Step 4: Wait for integration to be removed from grid
            self.wait_for_integration_not_visible(integration_name)

        allure.attach(
            f"Integration '{integration_name}' deleted",
            name="Integration Deleted",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Wait for integration to appear in grid: {integration_name}")
    def wait_for_integration_visible(self, integration_name: str, timeout: int = 30000) -> IntegrationsPage:
        """Wait for the integration to appear in the integrations grid.

        This is a lightweight wait that only checks if the integration link is visible.
        Use this after page refreshes or navigation to ensure the grid has loaded.

        Args:
            integration_name: The name of the integration
            timeout: Timeout in milliseconds

        Returns:
            Self for method chaining
        """
        with allure.step(f"Waiting for integration '{integration_name}' to appear in grid"):
            integration_link = self.page.locator(self.integration_name_link_selector_template.format(name=integration_name))
            expect(integration_link).to_be_visible(timeout=timeout)
        allure.attach(
            f"Integration '{integration_name}' found in grid",
            name="Integration Visibility",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Wait for integration {integration_name} to be removed from grid")
    def wait_for_integration_not_visible(self, integration_name: str, timeout: int = 30000) -> IntegrationsPage:
        """Wait for the integration to no longer appear in the integrations grid.

        Args:
            integration_name: The name of the integration
            timeout: Timeout in milliseconds

        Returns:
            Self for method chaining
        """
        integration_link = self.page.locator(self.integration_name_link_selector_template.format(name=integration_name))
        expect(integration_link).to_be_hidden(timeout=timeout)
        allure.attach(
            f"Integration '{integration_name}' removed from grid",
            name="Integration Removal",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Verify drawer header: {header_text}")
    def verify_drawer_header(self, header_text: str) -> IntegrationsPage:
        """Verify the drawer header text.

        Args:
            header_text: Expected header text

        Returns:
            Self for method chaining
        """
        with allure.step(f"Verifying drawer header: {header_text}"):
            header = self.page.locator(self.drawer_header_selector)
            expect(header).to_be_visible(timeout=10000)
            expect(header).to_have_text(header_text)

        allure.attach(header_text, name="Drawer Header Verification", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify drawer field: {label} = {value}")
    def verify_drawer_field(self, label: str, value: str, *, allow_no_label: bool = False) -> IntegrationsPage:
        """Verify a field in the drawer by label and value.

        Args:
            label: The field label
            value: The expected field value
            allow_no_label: If True, verify value exists even if label is not found

        Returns:
            Self for method chaining
        """
        with allure.step(f"Verifying {label}: {value}"):
            # Find the label with text content filter
            all_labels = self.page.locator(self.drawer_field_label_selector_template)
            label_count = all_labels.count()

            # Find the label with exact text or case-insensitive match
            label_element = None
            for i in range(label_count):
                current_label = all_labels.nth(i)
                label_text = current_label.text_content()
                if label_text and (label_text.strip() == label or label_text.strip().lower() == label.lower()):
                    label_element = current_label
                    break

            if label_element is not None:
                # Label found - use standard verification
                expect(label_element).to_be_visible(timeout=10000)

                # Find the parent stack and then the value
                # The structure is typically: MuiStack-root containing label (body2) and value (body1)
                parent_stack = label_element.locator('xpath=ancestor::div[contains(@class, "MuiStack-root")]')

                # Look for value in p.MuiTypography-body1 within the same stack
                # The actual HTML structure: <p class="MuiTypography-root MuiTypography-body1">gpt-4o</p>
                value_element = parent_stack.locator("p.MuiTypography-body1").filter(has_text=value)

                # If not found with exact text, try case-insensitive
                if value_element.count() == 0:
                    value_element = parent_stack.locator("p.MuiTypography-body1").filter(
                        has_text=re.compile(re.escape(value), re.IGNORECASE),
                    )

                # If still not found, search all body1 elements in the stack and match by text content
                if value_element.count() == 0:
                    all_body1 = parent_stack.locator("p.MuiTypography-body1")
                    for i in range(all_body1.count()):
                        try:
                            elem = all_body1.nth(i)
                            if elem.is_visible(timeout=500):
                                text = elem.text_content()
                                if text and text.strip() == value:
                                    value_element = elem
                                    break
                        except Exception:
                            continue

                expect(value_element.first).to_be_visible(timeout=10000)
            elif allow_no_label:
                # Label not found but allowed - verify value exists somewhere in drawer
                self.verify_drawer_field_value(value)
            else:
                # Label not found and not allowed
                msg = f"Label '{label}' not found in drawer"
                raise AssertionError(msg)

        allure.attach(f"{label}: {value}", name=f"Field Verification: {label}", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify drawer field value only: {value}")
    def verify_drawer_field_value(self, value: str) -> IntegrationsPage:
        """Verify a field value exists in the drawer when label might not be present.

        This method is useful for fields that might not have explicit labels,
        such as model names or other values displayed directly in the drawer.

        Args:
            value: The expected field value

        Returns:
            Self for method chaining
        """
        with allure.step(f"Verifying field value: {value}"):
            # First, ensure we're searching within the drawer container
            # The drawer is typically a div[role="presentation"] containing the drawer content
            drawer_container = self.page.locator('div[role="presentation"]:has(h2.MuiTypography-h2)')

            # If drawer container found, search within it; otherwise search entire page
            search_scope = drawer_container if drawer_container.count() > 0 else self.page

            # Look for the value - check p.MuiTypography-body1 elements (as shown in user's HTML)
            # The actual structure is: <p class="MuiTypography-root MuiTypography-body1 ...">gpt-4o</p>
            all_values = search_scope.locator("p.MuiTypography-body1")
            value_count = all_values.count()

            # Find the value with exact text match
            value_found = False
            found_text = None

            for i in range(value_count):
                try:
                    current_value = all_values.nth(i)
                    if not current_value.is_visible(timeout=1000):
                        continue
                    text_content = current_value.text_content()
                    if text_content:
                        text_trimmed = text_content.strip()
                        # Try exact match first (most reliable)
                        if text_trimmed == value:
                            expect(current_value).to_be_visible(timeout=10000)
                            value_found = True
                            found_text = text_trimmed
                            break
                except Exception:
                    continue

            # If exact match not found, try case-insensitive and starts-with
            if not value_found:
                for i in range(value_count):
                    try:
                        current_value = all_values.nth(i)
                        if not current_value.is_visible(timeout=1000):
                            continue
                        text_content = current_value.text_content()
                        if text_content:
                            text_trimmed = text_content.strip()
                            if (
                                text_trimmed.lower() == value.lower()
                                or text_trimmed.startswith(value)
                                or text_trimmed.lower().startswith(value.lower())
                            ):
                                expect(current_value).to_be_visible(timeout=10000)
                                value_found = True
                                found_text = text_trimmed
                                break
                    except Exception:
                        continue

            if not value_found:
                # Attach debug info about what values are actually in the drawer
                all_texts: list[str] = []
                for i in range(min(value_count, 20)):  # Limit to first 20 to avoid too much output
                    try:
                        current_value = all_values.nth(i)
                        if current_value.is_visible(timeout=500):
                            text = current_value.text_content()
                            if text is not None:
                                all_texts.append(text.strip())
                    except Exception:
                        continue

                allure.attach(
                    f"Expected value: '{value}'\nFound values in drawer (first 20):\n" + "\n".join(all_texts),
                    name="Drawer Values Debug",
                    attachment_type=allure.attachment_type.TEXT,
                )
                msg = f"Field value '{value}' not found in drawer. Found values: {all_texts[:10]}"
                raise AssertionError(msg)

        allure.attach(
            f"Found value: {found_text or value}",
            name="Field Value Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Verify API key is masked in drawer")
    def verify_api_key_masked(self) -> IntegrationsPage:
        """Verify that the API key is masked in the drawer.

        Returns:
            Self for method chaining
        """
        with allure.step("Verifying API key is masked"):
            # Check for lock icon
            lock_icon = self.page.locator(self.lock_icon_selector)
            expect(lock_icon).to_be_visible(timeout=10000)

            # Check for masked value
            masked_value = self.page.locator(self.api_key_masked_selector)
            expect(masked_value).to_be_visible(timeout=10000)

        allure.attach("API Key is masked", name="API Key Security Verification", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify created by in drawer")
    def verify_created_by_in_drawer(self, creator_name: str = "Okta User") -> IntegrationsPage:
        """Verify the created by chip in the drawer.

        Args:
            creator_name: The name of the creator

        Returns:
            Self for method chaining
        """
        with allure.step(f"Verifying created by in drawer: {creator_name}"):
            # Find the "Created by" label first
            all_labels = self.page.locator(self.drawer_field_label_selector_template)
            label_count = all_labels.count()

            created_by_label = None
            for i in range(label_count):
                current_label = all_labels.nth(i)
                if current_label.text_content() == "Created by":
                    created_by_label = current_label
                    break

            assert created_by_label is not None, "Label 'Created by' not found in drawer"

            # Find the parent stack
            parent_stack = created_by_label.locator("..").locator("..")

            # Find the chip within the stack - chip has role="button" and contains span with MuiChip-label
            chip = parent_stack.locator('div[role="button"].MuiChip-root')
            expect(chip).to_be_visible(timeout=10000)

            # Verify the chip contains the creator name
            chip_label = chip.locator("span.MuiChip-label")
            expect(chip_label).to_have_text(creator_name, timeout=10000)

        allure.attach(creator_name, name="Drawer Created By Verification", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Select integration row checkbox: {integration_name}")
    def select_integration_checkbox(self, integration_name: str) -> IntegrationsPage:
        """Select the checkbox for an integration by name.

        This method finds the correct integration row by name, verifies it's the right one,
        and clicks the checkbox within that row. It uses the same robust pattern as
        click_three_dots_menu for consistency and reliability.

        Args:
            integration_name: The name of the integration

        Returns:
            Self for method chaining
        """
        with allure.step(f"Selecting checkbox for integration: {integration_name}"):
            # Close any open drawers first to avoid confusion (same as click_three_dots_menu)
            try:
                drawer = self.page.locator('div[role="presentation"]:has(h2.MuiTypography-h2)')
                if drawer.count() > 0 and drawer.first.is_visible(timeout=1000):
                    self.page.keyboard.press("Escape")
                    self.page.wait_for_timeout(300)
            except Exception:
                pass

            # Wait for integration to appear in the grid first
            integration_link_selector = self.integration_name_link_selector_template.format(name=integration_name)

            # Wait for at least one integration link with this name to be visible (with longer timeout)
            with allure.step(f"Waiting for integration '{integration_name}' to appear in grid"):
                name_link: Locator | None = self.page.locator(integration_link_selector).first
                assert name_link is not None
                expect(name_link).to_be_visible(timeout=30000)

            # Find all integration name links and verify we get the exact match
            all_name_links = self.page.locator(integration_link_selector)

            # Wait a moment for grid to fully render
            self.page.wait_for_timeout(500)

            name_link_count = all_name_links.count()

            # Find the specific link with exact text match (same approach as click_three_dots_menu)
            name_link = None
            for i in range(name_link_count):
                try:
                    link = all_name_links.nth(i)
                    if link.is_visible(timeout=5000):
                        link_text = link.text_content()
                        if link_text and link_text.strip() == integration_name:
                            name_link = link
                            break
                except Exception:
                    continue

            if name_link is None:
                # Fallback: wait for first visible link with longer timeout
                with allure.step("Waiting for integration link to be visible"):
                    expect(all_name_links.first).to_be_visible(timeout=30000)
                    name_link = all_name_links.first
                    actual_text = name_link.text_content()
                    assert actual_text is not None, "Integration link has no text content"
                    assert actual_text.strip() == integration_name, (
                        f"Could not find exact match for '{integration_name}'. Found: '{actual_text}'"
                    )

            # Verify we found the correct link
            expect(name_link).to_be_visible(timeout=30000)
            actual_name = name_link.text_content()
            assert actual_name is not None, "Integration link has no text content"
            assert actual_name.strip() == integration_name, (
                f"Found wrong integration. Expected '{integration_name}', found '{actual_name}'"
            )

            allure.attach(
                f"Found correct integration link: '{actual_name}'",
                name="Integration Link Found",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Navigate up to find the data grid row (same approach as click_three_dots_menu)
            integration_row = name_link.locator('xpath=ancestor::div[@role="row"][1]')
            expect(integration_row).to_be_visible(timeout=10000)

            # Find the checkbox within this specific row (same pattern as finding three dots)
            checkbox_input = integration_row.locator('input[name="select_row"]')
            expect(checkbox_input).to_be_attached(timeout=20000)

            checkbox_root = checkbox_input.locator("xpath=ancestor::span[contains(@class, 'MuiButtonBase-root')]").first
            expect(checkbox_root).to_be_visible(timeout=20000)
            checkbox_root.click()
            expect(checkbox_input).to_be_checked(timeout=5000)

        allure.attach(
            f"Checkbox selected for integration: {integration_name}",
            name="Action",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Click Share with workspaces button")
    def click_share_with_workspaces(self) -> IntegrationsPage:
        """Click the Share with workspaces button.

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking Share with workspaces button"):
            share_button = self.page.locator(self.share_with_workspaces_button_selector)
            expect(share_button).to_be_visible(timeout=20000)
            expect(share_button).to_be_enabled(timeout=20000)
            share_button.click()

        allure.attach("Share with workspaces button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Set share modal rows per page to {rows}")
    def set_share_modal_rows_per_page(self, rows: int = 100) -> IntegrationsPage:
        """Adjust the share modal rows per page value.

        If pagination controls are not found, continues without error.

        Args:
            rows: Number of rows per page (default 100)

        Returns:
            Self for method chaining
        """
        try:
            share_dialog = self.page.locator('div[role="dialog"]').last
            expect(share_dialog).to_be_visible(timeout=20000)

            pagination_combobox = (
                share_dialog.locator('div[role="combobox"]')
                .filter(
                    has_text=re.compile(r"\d+"),
                )
                .first
            )

            expect(pagination_combobox).to_be_visible(timeout=5000)
            pagination_combobox.click()

            option = self.page.get_by_role("option", name=str(rows))
            expect(option).to_be_visible(timeout=10000)
            option.click()

            expect(pagination_combobox).to_have_text(str(rows), timeout=10000)
            allure.attach(f"Set rows per page to {rows}", name="Pagination Set", attachment_type=allure.attachment_type.TEXT)
        except Exception:
            # Pagination not available - skip silently
            pass

        return self

    @allure.step("Select workspace {workspace_name} in share modal")
    def select_workspace_in_share_modal(self, workspace_name: str) -> IntegrationsPage:
        """Select a workspace within the share modal grid."""
        # Integration share modal uses label structure, not grid rows like datasets
        # Structure: <label class="MuiFormControlLabel-root">...<p>workspace-name</p>...</label>
        workspace_label = self.page.locator(
            "label.MuiFormControlLabel-root",
            has=self.page.locator(f'p.MuiTypography-body1:has-text("{workspace_name}")'),
        )
        expect(workspace_label).to_be_visible(timeout=30000)

        # Find and click the checkbox within the label
        checkbox_input = workspace_label.locator('input[type="checkbox"]')
        expect(checkbox_input).to_be_attached(timeout=20000)

        # Click the label itself to toggle the checkbox
        workspace_label.click()
        expect(checkbox_input).to_be_checked(timeout=5000)
        return self

    @allure.step("Confirm integration share")
    def confirm_share(self) -> IntegrationsPage:
        """Click the SHARE button in the share modal.

        Uses the same pattern as dataset sharing.

        Returns:
            Self for method chaining
        """
        with allure.step("Locating and clicking SHARE button in modal"):
            share_button = self.page.locator(self.share_modal_share_button_selector)
            expect(share_button).to_be_visible(timeout=20000)
            expect(share_button).to_be_enabled(timeout=20000)
            share_button.click()

        allure.attach("SHARE button clicked in modal", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Confirm Share Anyway if prompted")
    def confirm_share_anyway_if_present(self, timeout: int = 5000) -> IntegrationsPage:
        """Confirm the Share Anyway prompt when present.

        Uses the same pattern as dataset sharing.

        Args:
            timeout: Timeout in milliseconds

        Returns:
            Self for method chaining
        """
        share_anyway_button = self.page.locator(self.share_anyway_button_selector)
        try:
            expect(share_anyway_button).to_be_visible(timeout=timeout)
            expect(share_anyway_button).to_be_enabled(timeout=timeout)
            share_anyway_button.click()
            allure.attach("Share Anyway prompt confirmed", name="Share Confirmation", attachment_type=allure.attachment_type.TEXT)
        except AssertionError:
            # Share Anyway prompt did not appear; proceed without action.
            allure.attach(
                "Share Anyway prompt not present; proceeding without confirmation.",
                name="Share Confirmation",
                attachment_type=allure.attachment_type.TEXT,
            )
        return self

    @allure.step("Wait for share success alert: {expected_message}")
    def wait_for_share_success_alert(self, expected_message: str = "Integration shared successfully") -> IntegrationsPage:
        """Wait for the share success alert message.

        Uses the same pattern as dataset sharing.

        Args:
            expected_message: The expected success message

        Returns:
            Self for method chaining
        """
        with allure.step(f"Waiting for share success alert: {expected_message}"):
            success_alert = self.page.locator(self.success_alert_selector, has_text=expected_message)
            expect(success_alert).to_be_visible(timeout=30000)
            actual_message = success_alert.text_content()
            allure.attach(f"Alert displayed: {actual_message}", name="Share Success", attachment_type=allure.attachment_type.TEXT)

        return self

    @allure.step("Close success alert if visible")
    def close_success_alert_if_present(self, timeout: int = 5000) -> IntegrationsPage:
        """Close the success alert popup if it is present.

        Uses the same pattern as dataset sharing.

        Args:
            timeout: Timeout in milliseconds

        Returns:
            Self for method chaining
        """
        close_button = self.page.locator(self.share_modal_close_button_selector).first
        try:
            close_button.wait_for(state="visible", timeout=timeout)
            close_button.click()
            allure.attach("Success alert closed", name="Alert Close", attachment_type=allure.attachment_type.TEXT)
        except Exception:
            # Alert not present or already closed
            allure.attach(
                "Success alert not present or already closed",
                name="Alert Close",
                attachment_type=allure.attachment_type.TEXT,
            )
        return self

    @allure.step("Verify workspace link in drawer: {workspace_name}")
    def verify_workspace_link_in_drawer(self, workspace_name: str) -> IntegrationsPage:
        """Verify that a workspace is linked to the integration in the drawer.

        Since one integration can be shared with multiple workspaces, this method
        verifies that the workspace name appears somewhere in the drawer, and
        optionally that there's a Revoke button indicating it's properly linked.

        Args:
            workspace_name: The name of the workspace to verify

        Returns:
            Self for method chaining
        """
        with allure.step(f"Verifying workspace link in drawer: {workspace_name}"):
            # Since one integration can be shared with multiple workspaces, we need to find
            # the workspace name anywhere in the drawer. The workspace appears as a button
            # with classes: MuiTypography-root MuiTypography-body1 MuiLink-root MuiLink-underlineHover MuiLink-button
            workspace_link = None

            # Strategy 1: Look for button with MuiLink-root containing the workspace name
            try:
                link_locator = self.page.locator(f'button.MuiLink-root:has-text("{workspace_name}")').first
                expect(link_locator).to_be_visible(timeout=5000)
                workspace_link = link_locator
            except:
                pass

            # Strategy 2: Look for any button containing the workspace name text
            if workspace_link is None:
                try:
                    all_buttons = self.page.locator("button")
                    button_count = all_buttons.count()
                    for i in range(button_count):
                        btn = all_buttons.nth(i)
                        btn_text = btn.text_content()
                        if btn_text and workspace_name in btn_text.strip():
                            expect(btn).to_be_visible(timeout=5000)
                            workspace_link = btn
                            break
                except:
                    pass

            # Strategy 3: Look for the text anywhere in the drawer and find its button ancestor
            if workspace_link is None:
                try:
                    workspace_text = self.page.get_by_text(workspace_name, exact=False).first
                    expect(workspace_text).to_be_visible(timeout=10000)
                    # Find the closest button ancestor
                    workspace_link = workspace_text.locator("xpath=ancestor::button").first
                    expect(workspace_link).to_be_visible(timeout=5000)
                except:
                    pass

            # Final verification - workspace link must be found
            assert workspace_link is not None, f"Workspace '{workspace_name}' not found in drawer"

            # Verify the workspace name is present in the link text
            link_text = workspace_link.text_content()
            assert workspace_name in (link_text or ""), f"Workspace name '{workspace_name}' not found in link text '{link_text}'"

            # Try to find Revoke buttons in the drawer (indicating shared workspaces exist)
            # This is optional since multiple workspaces may be shared
            try:
                revoke_buttons = self.page.locator('button[aria-label="Revoke"]')
                revoke_count = revoke_buttons.count()
                if revoke_count > 0:
                    allure.attach(
                        f"Found {revoke_count} Revoke button(s) in drawer",
                        name="Revoke Buttons Found",
                        attachment_type=allure.attachment_type.TEXT,
                    )
            except Exception:
                # Revoke buttons not found - that's okay, workspace name is verified
                pass

        allure.attach(
            f"Verified workspace link in drawer: {workspace_name}",
            name="Workspace Link Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Navigate to workspace shared with integration: {integration_name} -> {workspace_name}")
    def navigate_to_workspace_shared(self, integration_name: str, workspace_name: str) -> IntegrationsPage:
        """Navigate to a workspace that is shared with an integration.

        This method:
        1. Opens the integration drawer by clicking the three dots menu
        2. Locates the workspace link in the "Linked workspaces" list
        3. Clicks on the workspace link to navigate to that workspace

        Args:
            integration_name: The name of the integration
            workspace_name: The name of the workspace to navigate to

        Returns:
            Self for method chaining
        """
        with allure.step(f"Navigating to workspace '{workspace_name}' shared with integration '{integration_name}'"):
            # Step 1: Open integration drawer by clicking three dots menu
            self.click_three_dots_menu(integration_name)

            # Wait for drawer to open
            self.page.wait_for_timeout(500)

            # Step 2: Locate the workspace link in the Linked workspaces list
            # The workspace appears as a button with classes:
            # MuiTypography-root MuiTypography-body1 MuiLink-root MuiLink-underlineHover MuiLink-button
            workspace_link = None

            # Strategy 1: Look for button with MuiLink-root containing the workspace name
            try:
                link_locator = self.page.locator(f'button.MuiLink-root:has-text("{workspace_name}")').first
                expect(link_locator).to_be_visible(timeout=10000)
                workspace_link = link_locator
            except:
                pass

            # Strategy 2: Look for any button containing the workspace name text
            if workspace_link is None:
                try:
                    all_buttons = self.page.locator("button")
                    button_count = all_buttons.count()
                    for i in range(button_count):
                        btn = all_buttons.nth(i)
                        btn_text = btn.text_content()
                        if btn_text and workspace_name in btn_text.strip():
                            expect(btn).to_be_visible(timeout=5000)
                            workspace_link = btn
                            break
                except:
                    pass

            # Strategy 3: Look for the text anywhere in the drawer and find its button ancestor
            if workspace_link is None:
                try:
                    workspace_text = self.page.get_by_text(workspace_name, exact=False).first
                    expect(workspace_text).to_be_visible(timeout=10000)
                    # Find the closest button ancestor
                    workspace_link = workspace_text.locator("xpath=ancestor::button").first
                    expect(workspace_link).to_be_visible(timeout=5000)
                except:
                    pass

            # Verify workspace link was found
            assert workspace_link is not None, (
                f"Workspace '{workspace_name}' not found in Linked workspaces list for integration '{integration_name}'"
            )

            # Step 3: Click on the workspace link to navigate to the workspace
            expect(workspace_link).to_be_visible(timeout=10000)
            expect(workspace_link).to_be_enabled(timeout=10000)
            workspace_link.click()

            # Wait for navigation to workspace page
            self.page.wait_for_timeout(1000)

        allure.attach(
            f"Navigated to workspace '{workspace_name}' from integration '{integration_name}'",
            name="Navigation",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Share integration with workspace: {integration_name} -> {workspace_name}")
    def share_integration_with_workspace(
        self,
        integration_name: str,
        workspace_name: str,
        *,
        rows_per_page: int = 100,
    ) -> IntegrationsPage:
        """Share an existing integration with a workspace.

        This method follows the exact same pattern as dataset sharing:
        1. Ensure we're on the Integrations page (navigate if needed)
        2. Wait for integration to appear in grid (ensures grid is loaded)
        3. Select integration checkbox
        4. Click Share with workspaces
        5. Set share modal rows per page (important to see all workspaces)
        6. Select workspace in modal
        7. Confirm share
        8. Confirm Share Anyway if prompted
        9. Wait for success alert
        10. Close success alert if present

        Args:
            integration_name: Name of the integration to share
            workspace_name: Name of the workspace to share with
            rows_per_page: Number of rows per page in share modal (default 100)

        Returns:
            Self for method chaining
        """
        with allure.step(f"Sharing integration '{integration_name}' with workspace '{workspace_name}'"):
            # Ensure we're on the Integrations page (after creating integration, we should already be here,
            # but after page refreshes we might need to navigate)
            try:
                # Try to verify we're on the integrations page by checking for the header
                self.verify_integrations_header()
            except Exception:
                # If header not found, navigate to integrations page
                with allure.step("Navigating to Integrations tab"):
                    self.click_integrations_tab()
                    self.verify_integrations_header()

            # Wait for integration to appear in grid before attempting to select it
            # This ensures the grid has fully loaded, especially after page refreshes
            self.wait_for_integration_visible(integration_name, timeout=60000)
            self.select_integration_checkbox(integration_name)
            self.click_share_with_workspaces()
            self.set_share_modal_rows_per_page(rows=rows_per_page)
            self.select_workspace_in_share_modal(workspace_name)
            self.confirm_share()
            self.confirm_share_anyway_if_present()
            self.wait_for_share_success_alert("Integration shared successfully")
            self.close_success_alert_if_present()

        return self

    @allure.step("Create Azure AI Search Integration - Happy Path")
    def create_azure_ai_search_integration_happy_path(
        self,
        integration_name: str,
        integration_description: str,
        api_key: str,
        api_version: str,
        index_name: str,
        search_service_name: str,
    ) -> IntegrationsPage:
        """Complete happy path flow for creating Azure AI Search integration.

        This method handles:
        1. Navigate to Integrations tab
        2. Click New integration
        3. Select Data connector
        4. Select Azure AI Search Retriever
        5. Fill configuration
        6. Save configuration

        Args:
            integration_name: Name of the integration
            integration_description: Description of the integration
            api_key: API key value
            api_version: API version (e.g., "2024-05-01-preview")
            index_name: Index name
            search_service_name: Search service name

        Returns:
            Self for method chaining
        """
        with allure.step("Navigate to Integrations tab"):
            self.click_integrations_tab()
            self.verify_integrations_header()

        with allure.step("Click New integration button"):
            self.click_new_integration()

        with allure.step("Select Data connector type"):
            self.click_data_connector()

        with allure.step("Proceed to connector selection"):
            self.click_next()

        with allure.step("Select Azure AI Search Retriever"):
            self.click_azure_ai_retriever()

        with allure.step("Proceed to configuration form"):
            self.click_next()

        with allure.step("Fill integration configuration"):
            self.fill_name(integration_name)
            self.fill_description(integration_description)
            self.fill_api_key(api_key)
            self.select_api_version(api_version)
            self.fill_index_name(index_name)
            self.fill_search_service_name(search_service_name)

        with allure.step("Save integration configuration"):
            self.click_save_configuration()

        return self

    @allure.step("Create OpenAI Integration - Happy Path")
    def create_openai_integration_happy_path(
        self,
        integration_name: str,
        integration_description: str,
        api_key: str,
        model: str,
        max_tokens: str,
        prompt: str,
    ) -> IntegrationsPage:
        """Complete happy path flow for creating OpenAI integration.

        This method handles:
        1. Navigate to Integrations tab
        2. Click New integration
        3. Select LLM connector
        4. Select OpenAI
        5. Fill configuration
        6. Save configuration

        Args:
            integration_name: Name of the integration
            integration_description: Description of the integration
            api_key: API key value
            model: Model name (e.g., "gpt-4o")
            max_tokens: Max tokens value (e.g., "4000")
            prompt: Prompt text

        Returns:
            Self for method chaining
        """
        with allure.step("Navigate to Integrations tab"):
            self.click_integrations_tab()
            self.verify_integrations_header()

        with allure.step("Click New integration button"):
            self.click_new_integration()

        with allure.step("Select LLM connector type"):
            self.click_llm_connector()

        with allure.step("Proceed to connector selection"):
            self.click_next()

        with allure.step("Select OpenAI"):
            self.click_openai()

        with allure.step("Proceed to configuration form"):
            self.click_next()

        with allure.step("Fill integration configuration"):
            self.fill_name(integration_name)
            self.fill_description(integration_description)
            self.select_model(model)
            self.select_max_tokens(max_tokens)
            self.fill_api_key(api_key)
            self.fill_prompt(prompt)

        with allure.step("Save integration configuration"):
            self.click_save_configuration()

        return self

    @allure.step("Verify Azure AI Search Integration in Grid and Drawer")
    def verify_azure_ai_search_integration_complete(
        self,
        integration_name: str,
        integration_description: str,
        integration_type: str,
        api_version: str,
        index_name: str,
        search_service_name: str,
    ) -> IntegrationsPage:
        """Complete verification for Azure AI Search integration.

        Verifies:
        1. Integration appears in grid with correct details
        2. All drawer fields are correct

        Args:
            integration_name: Name of the integration
            integration_description: Description of the integration
            integration_type: Type of integration (e.g., "Data connector")
            api_version: API version
            index_name: Index name
            search_service_name: Search service name

        Returns:
            Self for method chaining
        """
        with allure.step("Verify integration appears in grid"):
            self.verify_integration_in_grid(
                integration_name=integration_name,
                description=integration_description,
                integration_type=integration_type,
            )
            self.verify_last_update_in_grid(integration_name=integration_name)

        with allure.step("Open integration details drawer"):
            self.click_three_dots_menu(integration_name)
            # Wait for drawer to open and verify we opened the correct one
            self.page.wait_for_timeout(500)

        with allure.step("Verify integration details in drawer"):
            # First verify we opened the correct drawer by checking the header matches
            self.verify_drawer_header(integration_name)
            # Double-check by verifying the Name field matches
            self.verify_drawer_field("Name", integration_name)
            self.verify_drawer_field("Description", integration_description)
            self.verify_drawer_field("API version", api_version)
            self.verify_drawer_field("Index name", index_name)
            self.verify_drawer_field("Search service name", search_service_name)
            self.verify_api_key_masked()
            self.verify_drawer_field("Type", integration_type)

        return self

    @allure.step("Verify OpenAI Integration in Grid and Drawer")
    def verify_openai_integration_complete(
        self,
        integration_name: str,
        integration_description: str,
        integration_type: str,
        model: str,
        max_tokens: str,
        prompt: str,
    ) -> IntegrationsPage:
        """Complete verification for OpenAI integration.

        Verifies:
        1. Integration appears in grid with correct details
        2. All drawer fields are correct

        Args:
            integration_name: Name of the integration
            integration_description: Description of the integration
            integration_type: Type of integration (e.g., "LLM")
            model: Model name
            max_tokens: Max tokens value
            prompt: Prompt text

        Returns:
            Self for method chaining
        """
        with allure.step("Verify integration appears in grid"):
            self.verify_integration_in_grid(
                integration_name=integration_name,
                description=integration_description,
                integration_type=integration_type,
            )
            self.verify_last_update_in_grid(integration_name=integration_name)

        with allure.step("Open integration details drawer"):
            self.click_three_dots_menu(integration_name)
            # Wait for drawer to open and verify we opened the correct one
            self.page.wait_for_timeout(500)

        with allure.step("Verify integration details in drawer"):
            # First verify we opened the correct drawer by checking the header matches
            self.verify_drawer_header(integration_name)
            # Double-check by verifying the Name field matches
            self.verify_drawer_field("Name", integration_name)
            self.verify_drawer_field("Description", integration_description)
            # Try "Model" first, then "Model Name" if not found, then fallback to value-only search
            try:
                self.verify_drawer_field("Model", model, allow_no_label=False)
            except AssertionError:
                try:
                    self.verify_drawer_field("Model Name", model, allow_no_label=False)
                except AssertionError:
                    # Fallback to value-only search if label not found
                    self.verify_drawer_field_value(model)
            self.verify_drawer_field("Max tokens", max_tokens, allow_no_label=True)
            self.verify_drawer_field("Prompt", prompt, allow_no_label=True)
            self.verify_api_key_masked()
            self.verify_drawer_field("Type", integration_type)

        return self
