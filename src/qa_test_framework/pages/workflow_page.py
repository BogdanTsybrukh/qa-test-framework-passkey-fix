"""Workflow page object model using Playwright."""

import json
import re
from contextlib import suppress

import allure
from playwright.sync_api import (
    FloatRect,
    Locator,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    expect,
)


class WorkflowPage:
    """Page Object Model for the workflow creation/edit page."""

    def __init__(self, page: Page) -> None:
        """Initialize workflow page.

        Args:
            page: Playwright page instance
        """
        self.page = page

        # Form input selectors
        self.workflow_name_input_selector = 'input#name[name="name"][required]'
        self.workflow_description_textarea_selector = 'textarea#description[name="description"]'

        # Save button selector - try multiple strategies
        self.save_button_selector = 'button[aria-label="Save workflow"]:has(span[data-testid="save"]), button[aria-label="Save"][data-testid="save-button"], button[aria-label="Save"]:has(span[data-testid="save"]), button:has(span[data-testid="save"])'
        self.workflow_loading_indicator_selector = (
            'div.MuiStack-root:has(span.MuiCircularProgress-root):has-text("Loading workflow...")'
        )

        # Workflow page verification selectors
        self.workflow_header_selector = 'h1, h2, h3, h4, h5, h6:has-text("Workflow")'

        # Nodes sidebar selectors
        self.llms_accordion_selector = 'button.MuiAccordionSummary-root:has(p:has-text("LLMs"))'
        self.data_connectors_accordion_selector = 'button.MuiAccordionSummary-root:has(p:has-text("Data connectors"))'
        self.agents_accordion_selector = 'button.MuiAccordionSummary-root:has(p:has-text("Agents"))'

        # Node selectors in sidebar
        # Updated to match new UI structure: aria-label is on div.MuiListItemText-root, button is parent MuiListItemButton-root
        self.sidebar_node_button_template = 'div.MuiListItemButton-root:has(div.MuiListItemText-root[aria-label="{node_name}"])'

        # Canvas selectors
        self.canvas_selector = "div.react-flow__pane.draggable"
        self.start_node_selector = 'div[data-id="opaque.node.start.v1"]'
        self.end_node_selector = 'div[data-id="opaque.node.end.v1"]'

        # Node handle selectors (dynamic based on node and handle names)
        self.node_output_handle_template = 'div[data-handleid="{handle_id}"][data-handlepos="right"]'
        self.node_input_handle_template = 'div[data-handleid="{handle_id}"][data-handlepos="left"]'

        # Node configuration selectors
        self.node_configuration_icon_selector = 'span[data-testid="settings"]'
        self.node_api_key_input_selector = 'input[placeholder*="API Key"], input[name*="apiKey"]'
        self.node_context_prompt_textarea_selector = 'textarea[placeholder*="context"], textarea[name*="context"]'
        self.save_changes_button_selector = 'button[aria-label="Save changes"]'

        # Workflow approval and launch selectors
        self.request_approval_button_selector = 'button#request-approval, button:has-text("Request approval")'
        self.workflow_status_selector = "div.MuiChip-root span.MuiChip-label"
        self.launch_workflow_button_selector = "button#launch-workflow"
        self.execution_tab_selector = (
            'button[role="tab"]:has-text("Execution"), '
            'button[role="tab"]:has(p:has-text("Execution")), '
            'p.MuiTypography-root:has-text("Execution")'
        )
        self.execution_tab_label_selector = 'p.MuiTypography-root:has-text("Execution")'
        self.request_context_summary_selector = 'button.MuiAccordionSummary-root:has(h6:has-text("Request context"))'
        self.request_context_section_selector = 'div.MuiAccordion-root:has(h6:has-text("Request context"))'
        self.request_context_key_input_selector = 'input[placeholder="key"]'
        self.request_context_value_input_selector = 'input[placeholder="value"]'
        self.request_context_add_button_selector = (
            'button[aria-label*="Add"], button:has-text("Add"), '
            'button:has(span[data-testid="add"]), button:has(span[data-testid="add_circle"]), '
            'button:has(span[data-testid="control_point"]), button:has(span[data-testid="plus"])'
        )
        self.prompt_textarea_selector = 'textarea[placeholder="Enter prompt"]'
        self.prompt_input_selector = (
            'div.MuiInputBase-root:has(legend:has-text("Prompt")) input, '
            'div:has(button:has-text("Run workflow")) input[type="text"]'
        )
        self.run_workflow_button_selector = 'button:has(span[data-testid="play_arrow"]):has-text("Run workflow")'

        # Workflow response selectors
        self.output_tab_selector = 'button[role="tab"]:has-text("Output")'
        self.error_alert_selector = "div.MuiAlert-root.MuiAlert-colorError"
        self.error_message_selector = "div.MuiAlert-message"
        self.workflow_output_container_selector = 'div.MuiBox-root:has(button[role="tab"]:has-text("Output"))'
        self.workflow_output_text_selector = (
            'div.MuiStack-root:has(button:has-text("Copy")) > div.MuiTypography-root.MuiTypography-body1'
        )
        self.workflow_output_markdown_selector = "div.wmde-markdown"
        self.workflow_trace_dialog_selector = 'div[role="dialog"]'
        self.workflow_trace_show_more_selector = 'button:has-text("Show more")'
        self.workflow_trace_pre_selector = "pre.MuiTypography-root"

    @allure.step("Fill workflow name: {workflow_name}")
    def fill_workflow_name(self, workflow_name: str) -> WorkflowPage:
        """Fill in the workflow name field.

        Args:
            workflow_name: The name for the workflow

        Returns:
            Self for method chaining
        """
        with allure.step(f"Entering workflow name: {workflow_name}"):
            name_input = self.page.locator(self.workflow_name_input_selector)
            expect(name_input).to_be_visible(timeout=30000)
            name_input.fill(workflow_name)

        allure.attach(workflow_name, name="Workflow Name", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Fill workflow description: {description}")
    def fill_workflow_description(self, description: str) -> WorkflowPage:
        """Fill in the workflow description field.

        Args:
            description: The description for the workflow

        Returns:
            Self for method chaining
        """
        with allure.step(f"Entering workflow description: {description}"):
            description_textarea = self.page.locator(self.workflow_description_textarea_selector)
            expect(description_textarea).to_be_visible(timeout=30000)
            description_textarea.fill(description)

        allure.attach(description, name="Workflow Description", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click Save button")
    def click_save(self) -> WorkflowPage:
        """Click the Save button to save the workflow.

        Returns:
            Self for method chaining
        """
        with allure.step("Clicking Save button"):
            save_button = self.page.locator(self.save_button_selector)
            expect(save_button).to_be_visible(timeout=30000)
            expect(save_button).to_be_enabled(timeout=30000)
            save_button.click()
            self.page.wait_for_timeout(2000)  # Wait for save to complete

        allure.attach("Save button clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Save workflow and wait for loading to complete")
    def save_workflow_and_wait_for_loading(self) -> WorkflowPage:
        """Click the Save button and wait for the loading indicator to finish.

        This method:
        1. Clicks the Save button
        2. Waits for the loading indicator (spinning circle) to appear (if it appears)
        3. Waits for the loading indicator to disappear (ensures save is complete)

        Returns:
            Self for method chaining
        """
        with allure.step("Clicking Save button"):
            save_button = self.page.locator(self.save_button_selector)
            expect(save_button).to_be_visible(timeout=30000)
            expect(save_button).to_be_enabled(timeout=30000)
            save_button.click()

        with allure.step("Wait for workflow loading to complete"):
            loading_indicator = self.page.locator(self.workflow_loading_indicator_selector).first
            try:
                # Wait for loading indicator to appear (if it appears)
                loading_indicator.wait_for(state="visible", timeout=5000)
            except PlaywrightTimeoutError:
                # Loading indicator didn't appear - save might have completed immediately
                pass
            else:
                # Loading indicator appeared - wait for it to disappear
                loading_indicator.wait_for(state="hidden", timeout=30000)

        allure.attach("Save button clicked and loading completed", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify workflow page is loaded")
    def verify_workflow_page_loaded(self) -> WorkflowPage:
        """Verify that the workflow page has loaded successfully.

        Returns:
            Self for method chaining
        """
        with allure.step("Verifying workflow page is loaded"):
            # Wait for the page to load by checking for the workflow header or form elements
            name_input = self.page.locator(self.workflow_name_input_selector)
            expect(name_input).to_be_visible(timeout=30000)

        allure.attach("Workflow page loaded successfully", name="Verification", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Create workflow with name: {workflow_name} and description: {description}")
    def create_workflow_happy_path(self, workflow_name: str, description: str) -> WorkflowPage:
        """Complete happy path flow for creating a workflow.

        This method handles:
        1. Fill workflow name
        2. Fill workflow description
        3. Click Save

        Args:
            workflow_name: Name of the workflow
            description: Description of the workflow

        Returns:
            Self for method chaining
        """
        with allure.step("Fill workflow form"):
            self.fill_workflow_name(workflow_name)
            self.fill_workflow_description(description)

        with allure.step("Save workflow"):
            self.click_save()
            with allure.step("Wait for workflow to finish loading"):
                loading_indicator = self.page.locator(self.workflow_loading_indicator_selector).first
                try:
                    loading_indicator.wait_for(state="visible", timeout=5000)
                except PlaywrightTimeoutError:
                    pass
                else:
                    loading_indicator.wait_for(state="hidden", timeout=30000)

        return self

    @allure.step("Expand accordion section: {section_name}")
    def expand_accordion(self, section_name: str) -> WorkflowPage:
        """Expand an accordion section in the Nodes sidebar.

        Args:
            section_name: Name of the accordion section (e.g., "LLMs", "Data connectors", "Agents")

        Returns:
            Self for method chaining
        """
        with allure.step(f"Expanding {section_name} accordion"):
            # Map section names to selectors
            selector_map = {
                "LLMs": self.llms_accordion_selector,
                "Data connectors": self.data_connectors_accordion_selector,
                "Agents": self.agents_accordion_selector,
            }

            selector = selector_map.get(section_name)
            if not selector:
                msg = f"Unknown accordion section: {section_name}"
                raise ValueError(msg)

            accordion_button = self.page.locator(selector)
            expect(accordion_button).to_be_visible(timeout=30000)

            # Check if already expanded by looking at aria-expanded attribute
            is_expanded = accordion_button.get_attribute("aria-expanded")
            if is_expanded != "true":
                accordion_button.click()
                self.page.wait_for_timeout(500)  # Wait for accordion animation

        allure.attach(f"{section_name} accordion expanded", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Drag node from sidebar to canvas: {node_name}")
    def drag_node_from_sidebar_to_canvas(
        self,
        node_name: str,
        target_x_offset: int = 400,
        target_y_offset: int = 100,
    ) -> WorkflowPage:
        """Drag a node from the sidebar to the canvas.

        Args:
            node_name: The aria-label of the node in the sidebar
            target_x_offset: X offset from the canvas origin (can be negative)
            target_y_offset: Y offset from the canvas origin (can be negative)

        Returns:
            Self for method chaining
        """
        with allure.step(f"Dragging node '{node_name}' from sidebar to canvas at ({target_x_offset}, {target_y_offset})"):
            # Locate the node button in the sidebar
            node_button_selector = self.sidebar_node_button_template.format(node_name=node_name)
            node_button = self.page.locator(node_button_selector)
            expect(node_button).to_be_visible(timeout=30000)

            # Locate the canvas
            canvas = self.page.locator(self.canvas_selector)
            expect(canvas).to_be_visible(timeout=30000)

            # Get bounding boxes
            button_box = node_button.bounding_box()
            canvas_box = canvas.bounding_box()

            if not button_box or not canvas_box:
                msg = "Could not get bounding boxes for drag operation"
                raise AssertionError(msg)

            # Calculate absolute positions on screen
            button_center_x = button_box["x"] + button_box["width"] / 2
            button_center_y = button_box["y"] + button_box["height"] / 2

            # For React Flow, the canvas center is roughly the viewport center
            # Calculate drop position: canvas center + offsets
            drop_x = canvas_box["x"] + canvas_box["width"] / 2 + target_x_offset
            drop_y = canvas_box["y"] + canvas_box["height"] / 2 + target_y_offset

            # Use lower-level mouse API for precise control
            self.page.mouse.move(button_center_x, button_center_y)
            self.page.mouse.down()
            self.page.wait_for_timeout(200)  # Wait for drag to register
            self.page.mouse.move(drop_x, drop_y, steps=10)  # Smooth movement
            self.page.wait_for_timeout(200)
            self.page.mouse.up()
            self.page.wait_for_timeout(2000)  # Wait for node to be fully rendered with handles

        allure.attach(
            f"Node '{node_name}' dragged to canvas at position ({target_x_offset}, {target_y_offset})",
            name="Drag Node",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Drag node relative to another node: {node_name} -> right of {reference_node}")
    def drag_node_relative_to(self, node_name: str, reference_node: str, x_offset: int = 310, y_offset: int = 0) -> WorkflowPage:
        """Drag a node from sidebar and position it relative to another node on canvas.

        Args:
            node_name: The aria-label of the node to drag from sidebar
            reference_node: The label of the reference node on canvas
            x_offset: X offset from reference node (default 310px to the right)
            y_offset: Y offset from reference node (default 0px, same height)

        Returns:
            Self for method chaining
        """
        with allure.step(f"Positioning '{node_name}' relative to '{reference_node}'"):
            # Get reference node position
            ref_x, ref_y = self._get_node_position(reference_node)

            # Calculate target position
            target_x = int(ref_x + x_offset)
            target_y = int(ref_y + y_offset)

            allure.attach(
                f"Reference '{reference_node}' at ({ref_x}, {ref_y})\nTarget position: ({target_x}, {target_y})",
                name="Position Calculation",
                attachment_type=allure.attachment_type.TEXT,
            )

            # Drag node to calculated position
            self.drag_node_from_sidebar_to_canvas(node_name, target_x, target_y)

        return self

    @allure.step("Click node in sidebar to add to canvas: {node_name}")
    def click_node_in_sidebar(self, node_name: str) -> WorkflowPage:
        """Click a node in the sidebar to add it to the canvas.

        This is an alternative to dragging - clicking adds the node to the center of the canvas.

        Args:
            node_name: The aria-label of the node in the sidebar

        Returns:
            Self for method chaining
        """
        with allure.step(f"Clicking node '{node_name}' in sidebar to add to canvas"):
            # Locate the node button in the sidebar
            node_button_selector = self.sidebar_node_button_template.format(node_name=node_name)
            node_button = self.page.locator(node_button_selector)
            expect(node_button).to_be_visible(timeout=30000)
            node_button.click()
            self.page.wait_for_timeout(2000)  # Wait longer for node to be fully rendered with handles

        allure.attach(f"Node '{node_name}' added to canvas", name="Add Node", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Drag node on canvas to position: {node_label} -> ({target_x}, {target_y})")
    def drag_node_on_canvas_to_position(self, node_label: str, target_x: int, target_y: int) -> WorkflowPage:
        """Drag a node that's already on the canvas to a specific position.

        Args:
            node_label: The label/aria-label of the node on canvas
            target_x: Target X coordinate on canvas
            target_y: Target Y coordinate on canvas (can be negative)

        Returns:
            Self for method chaining
        """
        with allure.step(f"Dragging '{node_label}' on canvas to position ({target_x}, {target_y})"):
            # Find the node on canvas
            node = self._find_node_on_canvas(node_label)
            expect(node).to_be_visible(timeout=30000)

            # Get canvas bounding box
            canvas = self.page.locator(self.canvas_selector)
            canvas_box = canvas.bounding_box()
            if not canvas_box:
                msg = "Could not get canvas bounding box"
                raise AssertionError(msg)

            # Get current node position
            node_box = node.bounding_box()
            if not node_box:
                msg = f"Could not get bounding box for node '{node_label}'"
                raise AssertionError(msg)

            # Calculate drop position: canvas center + target offsets
            drop_x = canvas_box["x"] + canvas_box["width"] / 2 + target_x
            drop_y = canvas_box["y"] + canvas_box["height"] / 2 + target_y

            # Get node center for dragging
            node_center_x = node_box["x"] + node_box["width"] / 2
            node_center_y = node_box["y"] + node_box["height"] / 2

            # Perform drag using mouse API
            self.page.mouse.move(node_center_x, node_center_y)
            self.page.mouse.down()
            self.page.wait_for_timeout(100)
            self.page.mouse.move(drop_x, drop_y, steps=10)
            self.page.wait_for_timeout(100)
            self.page.mouse.up()
            self.page.wait_for_timeout(500)  # Wait for position to settle

        allure.attach(
            f"Node '{node_label}' repositioned to ({target_x}, {target_y})",
            name="Node Repositioned",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    def _get_node_position(self, node_label: str) -> tuple[float, float]:
        """Get the position of a node on the canvas.

        Args:
            node_label: The label/name of the node

        Returns:
            Tuple of (x, y) coordinates
        """
        node = self._find_node_on_canvas(node_label)
        expect(node).to_be_visible(timeout=10000)

        # Get the transform style to extract position
        style = node.get_attribute("style") or ""

        # Parse translate(Xpx, Ypx) from transform style
        match = re.search(r"translate\(([0-9.-]+)px,\s*([0-9.-]+)px\)", style)
        if match:
            x = float(match.group(1))
            y = float(match.group(2))
            return (x, y)

        # Default position if not found
        return (0.0, 0.0)

    def _get_canvas_bounding_box(self) -> FloatRect:
        """Get the canvas bounding box.

        Returns:
            Bounding box dictionary
        """
        canvas = self.page.locator(self.canvas_selector)
        expect(canvas).to_be_visible(timeout=20000)
        bbox = canvas.bounding_box()
        if not bbox:
            msg = "Could not get canvas bounding box"
            raise AssertionError(msg)
        return bbox

    def _find_node_on_canvas(self, node_label: str) -> Locator:
        """Helper method to find a node on the canvas using multiple strategies.

        Args:
            node_label: The label/name of the node to find

        Returns:
            The located node element
        """
        # Strategy 1: Built-in nodes (Start, End)
        if node_label == "Start":
            return self.page.locator(self.start_node_selector)
        if node_label == "End":
            return self.page.locator(self.end_node_selector)

        # Strategy 2: Try finding by aria-label (for custom integrations)
        node = (
            self.page.locator(f'p.MuiTypography-root[aria-label="{node_label}"]')
            .locator('xpath=ancestor::div[@role="group"]')
            .first
        )
        if node.count() > 0:
            try:
                expect(node).to_be_visible(timeout=2000)
            except:
                pass
            else:
                return node

        # Strategy 3: Try finding by exact text content within node card (for agents and services like "OpenAI Service")
        # Look for p.MuiTypography with exact text, then go up to the node group
        node = (
            self.page.locator(f'div.react-flow__node p.MuiTypography-root.MuiTypography-noWrap:text-is("{node_label}")')
            .locator('xpath=ancestor::div[@role="group"]')
            .first
        )
        if node.count() > 0:
            try:
                expect(node).to_be_visible(timeout=2000)
            except:
                pass
            else:
                return node

        # Strategy 4: Try finding by has-text (more flexible for agents and services)
        node = self.page.locator(f'div.react-flow__node:has(p.MuiTypography-root:has-text("{node_label}"))').first
        if node.count() > 0:
            try:
                expect(node).to_be_visible(timeout=2000)
            except:
                pass
            else:
                return node

        # Strategy 5: Try partial text match (in case name is truncated on canvas)
        # Get all nodes on canvas and find by partial text match
        all_nodes = self.page.locator("div.react-flow__node[data-id]")
        node_count = all_nodes.count()
        for i in range(node_count):
            current_node = all_nodes.nth(i)
            node_text = current_node.text_content() or ""
            if node_label in node_text:
                return current_node

        # If all strategies fail, return a locator that will fail with a clear error
        return self.page.locator(f'div[data-testid="node-{node_label}"]')

    @allure.step("Connect nodes: {source_node_label} ({source_handle}) -> {target_node_label} ({target_handle})")
    def connect_nodes(
        self,
        source_node_label: str,
        source_handle: str,
        target_node_label: str,
        target_handle: str,
    ) -> WorkflowPage:
        """Connect two nodes by dragging from source handle to target handle.

        Args:
            source_node_label: Label/aria-label of the source node (e.g., "Start", "Business Name Extractor xyz")
            source_handle: Handle ID on source node (e.g., "results", "response")
            target_node_label: Label/aria-label of the target node
            target_handle: Handle ID on target node (e.g., "prompt", "query", "results")

        Returns:
            Self for method chaining
        """
        with allure.step(f"Connecting {source_node_label}.{source_handle} -> {target_node_label}.{target_handle}"):
            # Find the source node on canvas
            source_node = self._find_node_on_canvas(source_node_label)
            expect(source_node).to_be_visible(timeout=30000)

            # Find the source handle (output) - try multiple strategies
            source_handle_selectors = [
                f'div[data-handleid="{source_handle}"][data-handlepos="right"]',
                f'div[data-handleid="{source_handle}"].source',
                f'div[data-testid="output-{source_handle}"] div[data-handlepos="right"]',
            ]

            source_handle_element = None
            for selector in source_handle_selectors:
                elem = source_node.locator(selector).first
                if elem.count() > 0:
                    try:
                        expect(elem).to_be_visible(timeout=5000)
                        source_handle_element = elem
                        break
                    except:
                        continue

            if source_handle_element is None:
                msg = f"Could not find source handle '{source_handle}' on node '{source_node_label}'"
                raise AssertionError(msg)

            # Find the target node on canvas
            target_node = self._find_node_on_canvas(target_node_label)
            expect(target_node).to_be_visible(timeout=30000)

            # Wait a bit for target node to fully render its handles
            self.page.wait_for_timeout(500)

            # Find the target handle (input) - try multiple strategies
            target_handle_selectors = [
                f'div[data-handleid="{target_handle}"][data-handlepos="left"]',
                f'div[data-handleid="{target_handle}"].target',
                f'div[data-testid="input-{target_handle}"] div[data-handlepos="left"]',
            ]

            target_handle_element = None
            for selector in target_handle_selectors:
                elem = target_node.locator(selector).first
                if elem.count() > 0:
                    try:
                        expect(elem).to_be_visible(timeout=5000)
                        target_handle_element = elem
                        break
                    except:
                        continue

            if target_handle_element is None:
                msg = f"Could not find target handle '{target_handle}' on node '{target_node_label}'"
                raise AssertionError(msg)

            # Perform the drag and drop connection using lower-level mouse actions
            # This is more reliable for React Flow handles that may have overlapping elements
            source_box = source_handle_element.bounding_box()
            target_box = target_handle_element.bounding_box()

            if source_box and target_box:
                # Calculate center points of handles
                source_x = source_box["x"] + source_box["width"] / 2
                source_y = source_box["y"] + source_box["height"] / 2
                target_x = target_box["x"] + target_box["width"] / 2
                target_y = target_box["y"] + target_box["height"] / 2

                # Perform drag using mouse actions
                self.page.mouse.move(source_x, source_y)
                self.page.mouse.down()
                self.page.wait_for_timeout(100)  # Small delay for drag to register
                self.page.mouse.move(target_x, target_y, steps=5)  # Smooth movement
                self.page.wait_for_timeout(100)
                self.page.mouse.up()
            else:
                # Fallback to standard drag_to
                source_handle_element.drag_to(target_handle_element, force=True)

            self.page.wait_for_timeout(500)  # Wait for connection to be established

        allure.attach(
            f"Connected: {source_node_label}.{source_handle} -> {target_node_label}.{target_handle}",
            name="Node Connection",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Verify node exists on canvas: {node_label}")
    def verify_node_on_canvas(self, node_label: str) -> WorkflowPage:
        """Verify that a node exists on the canvas.

        Args:
            node_label: The aria-label or text of the node

        Returns:
            Self for method chaining
        """
        with allure.step(f"Verifying node '{node_label}' exists on canvas"):
            node = self._find_node_on_canvas(node_label)
            expect(node).to_be_visible(timeout=30000)

        allure.attach(
            f"Node '{node_label}' found on canvas",
            name="Node Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Open node settings: {node_label}")
    def open_node_settings(self, node_label: str) -> WorkflowPage:
        """Open the settings dialog for a node by clicking its configuration icon.

        Note: The configuration icon appears after clicking on the node.

        Args:
            node_label: The label/name of the node

        Returns:
            Self for method chaining
        """
        with allure.step(f"Opening settings for node '{node_label}'"):
            # Find the node on canvas
            node = self._find_node_on_canvas(node_label)
            expect(node).to_be_visible(timeout=30000)

            # Click on the node to reveal the configuration icon
            with allure.step("Click on node to reveal configuration icon"):
                node.click()
                self.page.wait_for_timeout(500)  # Wait for configuration icon to appear

            # Find and click the configuration icon within the node
            configuration_icon = node.locator(self.node_configuration_icon_selector)
            expect(configuration_icon).to_be_visible(timeout=20000)
            configuration_icon.click()
            self.page.wait_for_timeout(1000)  # Wait for settings dialog to open

        allure.attach(f"Opened settings for '{node_label}'", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Fill node API key: {api_key}")
    def fill_node_api_key(self, api_key: str) -> WorkflowPage:
        """Fill the API key field in the node configuration dialog.

        Args:
            api_key: The API key value to fill

        Returns:
            Self for method chaining
        """
        with allure.step("Entering API key"):
            api_key_input = self.page.locator(self.node_api_key_input_selector)
            expect(api_key_input).to_be_visible(timeout=20000)
            api_key_input.fill(api_key)

        allure.attach("API key entered", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Fill node context prompt")
    def fill_node_context_prompt(self, prompt: str) -> WorkflowPage:
        """Fill the context prompt field in the node configuration dialog.

        Args:
            prompt: The context prompt text to fill

        Returns:
            Self for method chaining
        """
        with allure.step("Entering context prompt"):
            prompt_textarea = self.page.locator(self.node_context_prompt_textarea_selector)
            expect(prompt_textarea).to_be_visible(timeout=20000)
            prompt_textarea.fill(prompt)

        allure.attach(prompt, name="Context Prompt", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click Save changes")
    def click_save_changes(self) -> WorkflowPage:
        """Click the Save changes button in the node configuration dialog.

        Returns:
            Self for method chaining
        """
        with allure.step("Clicking Save changes button"):
            save_button = self.page.locator(self.save_changes_button_selector)
            expect(save_button).to_be_visible(timeout=20000)
            expect(save_button).to_be_enabled(timeout=20000)
            save_button.click()
            self.page.wait_for_timeout(2000)  # Wait for changes to be saved

        allure.attach("Save changes clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click Request approval button")
    def click_request_approval(self) -> WorkflowPage:
        """Click the Request approval button.

        Returns:
            Self for method chaining
        """
        with allure.step("Clicking Request approval button"):
            # Try ID selector first (more reliable), then fallback to text selector
            request_approval_button = self.page.locator("button#request-approval")
            if request_approval_button.count() == 0 or not request_approval_button.first.is_visible(timeout=2000):
                request_approval_button = self.page.locator('button:has-text("Request approval")')

            expect(request_approval_button).to_be_visible(timeout=30000)
            expect(request_approval_button).to_be_enabled(timeout=30000)
            request_approval_button.click()
            self.page.wait_for_timeout(2000)  # Wait for status to update

        allure.attach("Request approval clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Verify workflow status: {expected_status}")
    def verify_workflow_status(self, expected_status: str) -> WorkflowPage:
        """Verify the workflow status matches the expected value.

        Args:
            expected_status: Expected status text (e.g., "Ready to launch", "Running")

        Returns:
            Self for method chaining
        """
        with allure.step(f"Verifying workflow status is '{expected_status}'"):
            status_chip = self.page.locator(self.workflow_status_selector).filter(has_text=expected_status)
            expect(status_chip).to_be_visible(timeout=50000)

        allure.attach(
            f"Status verified: {expected_status}",
            name="Status Verification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Click Launch workflow button")
    def click_launch_workflow(self) -> WorkflowPage:
        """Click the Launch workflow button and confirm in the modal.

        Note: After clicking the first Launch workflow button, a confirmation modal appears
        with Cancel and Launch workflow buttons. We need to click Launch workflow again.

        Returns:
            Self for method chaining
        """
        with allure.step("Clicking Launch workflow button"):
            launch_button = self.page.locator(self.launch_workflow_button_selector)
            expect(launch_button).to_be_visible(timeout=20000)
            expect(launch_button).to_be_enabled(timeout=20000)
            launch_button.click()
            self.page.wait_for_timeout(1000)  # Wait for confirmation modal to appear

        with allure.step("Confirm launch in modal"):
            # Click the Launch workflow button in the confirmation modal
            modal_launch_button = self.page.locator('button:has-text("Launch workflow")').last
            expect(modal_launch_button).to_be_visible(timeout=20000)
            expect(modal_launch_button).to_be_enabled(timeout=20000)
            modal_launch_button.click()
            self.page.wait_for_timeout(2000)  # Wait for workflow to launch

        allure.attach("Launch workflow confirmed", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Click Execution tab")
    def click_execution_tab(self) -> WorkflowPage:
        """Click the Execution tab.

        Returns:
            Self for method chaining
        """
        with allure.step("Clicking Execution tab"):
            execution_tab_candidates = [
                self.page.locator('button[role="tab"]:has-text("Execution")').first,
                self.page.locator('button[role="tab"]:has(p:has-text("Execution"))').first,
                self.page.locator(self.execution_tab_label_selector).first,
            ]

            execution_tab = None
            for candidate in execution_tab_candidates:
                try:
                    if candidate.count() > 0 and candidate.is_visible():
                        execution_tab = candidate
                        break
                except Exception:
                    continue

            if execution_tab is None:
                for candidate in execution_tab_candidates:
                    try:
                        expect(candidate).to_be_visible(timeout=20000)
                        execution_tab = candidate
                        break
                    except Exception:
                        continue

            if execution_tab is None:
                msg = "Could not locate Execution tab."
                raise AssertionError(msg)

            execution_tab.click()
            self.page.wait_for_timeout(1000)  # Wait for tab to load

        allure.attach("Execution tab clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    def is_ready_for_execution(self, workflow_uuid: str | None = None) -> bool:
        """Check whether the current page is already a workflow page with execution controls."""
        if workflow_uuid:
            expected_execution_fragment = f"/workflows/{workflow_uuid}/execution"
            if expected_execution_fragment in self.page.url:
                return True
            if workflow_uuid not in self.page.url:
                return False

        candidate_locators = [
            self.page.locator(self.run_workflow_button_selector).first,
            self.page.locator(self.prompt_input_selector).first,
            self.page.locator(self.prompt_textarea_selector).first,
            self.page.locator('button[role="tab"]:has-text("Execution")').first,
        ]

        for locator in candidate_locators:
            try:
                if locator.count() > 0 and locator.is_visible():
                    return True
            except Exception:
                continue

        return False

    @allure.step("Wait for workflow page to open")
    def wait_for_workflow_page(self, workflow_uuid: str | None = None) -> WorkflowPage:
        """Wait until the workflow details page is open after selecting a workflow from the grid."""
        if workflow_uuid:
            expect(self.page).to_have_url(re.compile(f".*{re.escape(workflow_uuid)}.*"), timeout=30000)

        candidate_locators = [
            self.page.locator('button[role="tab"]:has-text("Execution")').first,
            self.page.locator(self.workflow_status_selector).first,
            self.page.locator(self.run_workflow_button_selector).first,
        ]

        for candidate in candidate_locators:
            try:
                expect(candidate).to_be_visible(timeout=30000)
            except Exception:
                continue
            else:
                return self

        msg = "Workflow page did not open after selecting workflow."
        raise AssertionError(msg)

    @allure.step("Fill prompt: {prompt}")
    def fill_prompt(self, prompt: str) -> WorkflowPage:
        """Fill the prompt field in the Execution tab.

        Args:
            prompt: The prompt text to enter

        Returns:
            Self for method chaining
        """
        with allure.step("Entering prompt"):
            prompt_field_candidates = [
                self.page.locator(self.prompt_input_selector).first,
                self.page.locator(self.prompt_textarea_selector).first,
            ]

            prompt_field = None
            for candidate in prompt_field_candidates:
                if candidate.count() > 0 and candidate.is_visible():
                    prompt_field = candidate
                    break

            if prompt_field is None:
                for candidate in prompt_field_candidates:
                    try:
                        expect(candidate).to_be_visible(timeout=20000)
                        prompt_field = candidate
                        break
                    except Exception:
                        continue

            if prompt_field is None:
                msg = "Could not locate execution prompt input/textarea."
                raise AssertionError(msg)

            prompt_field.fill(prompt)

        allure.attach(prompt, name="Prompt", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Set request context: {key}={value}")
    def set_request_context(self, key: str, value: str) -> WorkflowPage:
        """Expand the request-context section and fill one key/value pair."""
        summary = self.page.locator(self.request_context_summary_selector).first
        expect(summary).to_be_visible(timeout=20000)

        with suppress(Exception):
            expanded = summary.get_attribute("aria-expanded")
            if expanded != "true":
                summary.click()
                self.page.wait_for_timeout(500)

        key_input = self.page.locator(self.request_context_key_input_selector).first
        value_input = self.page.locator(self.request_context_value_input_selector).first
        expect(key_input).to_be_visible(timeout=20000)
        expect(value_input).to_be_visible(timeout=20000)
        key_input.fill(key)
        value_input.fill(value)

        allure.attach(
            f"{key}={value}",
            name="Request Context",
            attachment_type=allure.attachment_type.TEXT,
        )
        return self

    @allure.step("Set multiple request context fields")
    def set_request_context_entries(self, entries: dict[str, str]) -> WorkflowPage:
        """Fill multiple request-context key/value pairs on the execution page."""
        if not entries:
            return self

        summary = self.page.locator(self.request_context_summary_selector).first
        expect(summary).to_be_visible(timeout=20000)
        with suppress(Exception):
            expanded = summary.get_attribute("aria-expanded")
            if expanded != "true":
                summary.click()
                self.page.wait_for_timeout(500)

        section = self.page.locator(self.request_context_section_selector).first
        key_inputs = section.locator(self.request_context_key_input_selector)
        value_inputs = section.locator(self.request_context_value_input_selector)

        while key_inputs.count() < len(entries) or value_inputs.count() < len(entries):
            add_button = section.locator(self.request_context_add_button_selector).first
            if add_button.count() == 0 or not add_button.is_visible():
                break
            add_button.click()
            self.page.wait_for_timeout(300)
            key_inputs = section.locator(self.request_context_key_input_selector)
            value_inputs = section.locator(self.request_context_value_input_selector)

        if key_inputs.count() < len(entries) or value_inputs.count() < len(entries):
            msg = "Not enough request-context input rows available to set all entries."
            raise AssertionError(msg)

        for index, (key, value) in enumerate(entries.items()):
            key_inputs.nth(index).fill(key)
            value_inputs.nth(index).fill(value)

        allure.attach(
            json.dumps(entries, indent=2),
            name="Request Context Entries",
            attachment_type=allure.attachment_type.JSON,
        )
        return self

    @allure.step("Click workflow node by id: {node_id}")
    def click_workflow_node_by_id(self, node_id: str) -> WorkflowPage:
        """Click a workflow graph node by its canvas node id."""
        node = self.page.locator(f'div.react-flow__node[data-id="{node_id}"]').first
        expect(node).to_be_visible(timeout=30000)
        node.click(force=True)
        self.page.wait_for_timeout(500)
        return self

    @allure.step("Expand trace details modal")
    def expand_trace_modal(self) -> WorkflowPage:
        """Open full trace payload from the node execution dialog if Show more is available."""
        dialog = self.page.locator(self.workflow_trace_dialog_selector).last
        expect(dialog).to_be_visible(timeout=20000)

        show_more_button = dialog.locator(self.workflow_trace_show_more_selector).first
        if show_more_button.count() > 0:
            try:
                if show_more_button.is_visible():
                    show_more_button.click()
                    self.page.wait_for_timeout(500)
            except Exception:
                pass

        return self

    @allure.step("Extract trace modal payload")
    def extract_trace_modal_payload(self) -> str:
        """Extract the trace JSON/preformatted payload shown in the node execution dialog."""
        dialog = self.page.locator(self.workflow_trace_dialog_selector).last
        expect(dialog).to_be_visible(timeout=20000)

        pre_block = dialog.locator(self.workflow_trace_pre_selector).last
        expect(pre_block).to_be_visible(timeout=20000)
        payload = (pre_block.text_content() or "").strip()
        if not payload:
            msg = "Trace modal payload is empty."
            raise AssertionError(msg)

        allure.attach(
            payload,
            name="Workflow Trace Payload",
            attachment_type=allure.attachment_type.TEXT,
        )
        return payload

    @allure.step("Click Run workflow button")
    def click_run_workflow(self) -> WorkflowPage:
        """Click the Run workflow button.

        Returns:
            Self for method chaining
        """
        with allure.step("Clicking Run workflow button"):
            run_button = self.page.locator(self.run_workflow_button_selector)
            expect(run_button).to_be_visible(timeout=20000)
            expect(run_button).to_be_enabled(timeout=20000)
            run_button.click()
            self.page.wait_for_timeout(2000)  # Wait for workflow execution to start

        allure.attach("Run workflow clicked", name="Action", attachment_type=allure.attachment_type.TEXT)
        return self

    @allure.step("Check workflow execution response")
    def check_workflow_response(self) -> WorkflowPage:
        """Check if the workflow execution completed and verify no errors occurred.

        Args:
            timeout: Maximum time to wait for response (default 60 seconds)

        Returns:
            Self for method chaining

        Raises:
            AssertionError: If an error alert is found
        """
        with allure.step("Waiting for workflow execution to complete"):
            # Wait a bit for the workflow to start processing
            self.page.wait_for_timeout(3000)

            # Check for error alerts
            error_alert = self.page.locator(self.error_alert_selector)

            # Wait briefly to see if an error appears
            try:
                expect(error_alert).to_be_visible(timeout=5000)
                # If error is visible, extract the message and fail
                error_message = error_alert.locator(self.error_message_selector).text_content()

                allure.attach(
                    f"Workflow execution failed with error: {error_message}",
                    name="Workflow Error",
                    attachment_type=allure.attachment_type.TEXT,
                )

                msg = f"Workflow execution failed: {error_message}"
                raise AssertionError(msg)

            except AssertionError as e:
                if "Workflow execution failed" in str(e):
                    raise
                # No error alert found - this is good, continue

            # If no error, verify the Output tab is present (indicates response area is ready)
            output_tab = self.page.locator(self.output_tab_selector)
            expect(output_tab).to_be_visible(timeout=10000)

            allure.attach(
                "Workflow execution completed without errors",
                name="Execution Status",
                attachment_type=allure.attachment_type.TEXT,
            )

        return self

    @allure.step("Extract workflow output text")
    def extract_workflow_output_text(self, timeout: int = 1000) -> str:
        """Extract the latest response text shown in the workflow output panel."""
        output_tab = self.page.locator(self.output_tab_selector)
        expect(output_tab).to_be_visible(timeout=timeout)
        output_tab.click()
        self.page.wait_for_timeout(500)

        output_container = self.page.locator(self.workflow_output_container_selector).first
        expect(output_container).to_be_visible(timeout=timeout)

        try:
            markdown_output = output_container.locator(self.workflow_output_markdown_selector).first
            expect(markdown_output).to_be_visible(timeout=timeout)
            markdown_text = (markdown_output.text_content() or "").strip()
            if markdown_text:
                allure.attach(
                    markdown_text,
                    name="Workflow Output Text (Markdown Selector)",
                    attachment_type=allure.attachment_type.TEXT,
                )
                return markdown_text
        except Exception:
            pass

        preferred_output = output_container.locator(self.workflow_output_text_selector).first
        try:
            expect(preferred_output).to_be_visible(timeout=1000)
            preferred_text = (preferred_output.text_content() or "").strip()
            if preferred_text:
                allure.attach(
                    preferred_text,
                    name="Workflow Output Text (Preferred Selector)",
                    attachment_type=allure.attachment_type.TEXT,
                )
                return preferred_text
        except Exception:
            pass

        body_text_elements = output_container.locator("div.MuiTypography-root.MuiTypography-body1")
        expect(body_text_elements.first).to_be_visible(timeout=timeout)

        all_texts = [(text or "").strip() for text in body_text_elements.all_text_contents()]
        excluded_values = {"Output", "Trace", "Copy", "Show less", "Show more"}
        non_empty_texts: list[str] = [str(text) for text in all_texts if text and text not in excluded_values]

        if not non_empty_texts:
            msg = "No non-empty workflow output text found in output panel."
            raise AssertionError(msg)

        response_text = str(max(non_empty_texts, key=len))
        allure.attach(
            response_text,
            name="Workflow Output Text (Fallback Selector)",
            attachment_type=allure.attachment_type.TEXT,
        )
        return response_text
