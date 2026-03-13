"""
Guardrails workflow service for managing guardrails-enabled workflows.

This service extends AgenticAIWorkflowService with guardrails-specific operations
and provides reusable methods for common workflow setup patterns.
"""

import json
from typing import Any

import allure

from qa_test_framework.services.agentic_ai_workflow_service import (
    AgenticAIWorkflowService,
)
from tests.agentic.dataprovider.ai_provider_config import (
    AIProviderConfig,
    AIProviderRegistry,
)


class GuardrailsWorkflowService(AgenticAIWorkflowService):
    """Service layer for guardrails-enabled workflow operations."""

    @staticmethod
    @allure.step("Load OpenAI provider configuration")
    def load_openai_provider_config() -> tuple[AIProviderConfig, str]:
        """Load OpenAI provider configuration from registry.

        Returns:
            Tuple of (AIProviderConfig, api_key)

        Raises:
            KeyError: If OpenAI provider is not registered
            ValueError: If API key is missing
        """
        provider = AIProviderRegistry.get_provider("openai")
        api_key = provider.api_key

        allure.attach(
            json.dumps(provider.to_payload_fragment(), indent=2),
            name="openai_provider_metadata",
            attachment_type=allure.attachment_type.JSON,
        )

        return provider, api_key

    @allure.step("Create OpenAI workflow container")
    def create_openai_workflow_container(
        self,
        workspace_uuid: str,
        workflow_name: str | None = None,
    ) -> dict[str, Any]:
        """Create an empty workflow container for OpenAI configuration.

        Args:
            workspace_uuid: UUID of the workspace
            workflow_name: Optional name for the workflow

        Returns:
            Dictionary containing workflow creation response with 'uuid' key
        """
        workflow_data = self.create_workflow(workspace_uuid, workflow_name=workflow_name)

        allure.attach(
            json.dumps(workflow_data, indent=2),
            name="workflow_creation",
            attachment_type=allure.attachment_type.JSON,
        )

        return workflow_data

    @allure.step("Patch workflow with OpenAI node configuration")
    def patch_workflow_with_openai_config(
        self,
        workflow_uuid: str,
        api_key: str,
        model_name: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        context_prompt: str = "You are a helpful AI assistant.",
        *,
        guardrails_enabled: bool = False,
    ) -> dict[str, Any]:
        """Patch workflow with basic OpenAI node configuration.

        Args:
            workflow_uuid: UUID of the workflow to patch
            api_key: OpenAI API key
            model_name: Model name (default: "gpt-4")
            temperature: Temperature setting (default: 0.7)
            max_tokens: Maximum tokens (default: 2000)
            context_prompt: Context prompt for the AI
            guardrails_enabled: Whether to enable guardrails (default: False)

        Returns:
            Dictionary containing patched workflow response
        """
        patch_payload = self.build_openai_patch_payload(
            api_key=api_key,
            model_name=model_name,
            temperature=temperature,
            max_tokens=max_tokens,
            context_prompt=context_prompt,
            guardrails_enabled=guardrails_enabled,
        )

        patch_response = self.patch_workflow(workflow_uuid, patch_payload)
        assert "workflowGraph" in patch_response, "Workflow graph should be present after patch."

        allure.attach(
            json.dumps(patch_payload, indent=2),
            name="openai_patch_payload",
            attachment_type=allure.attachment_type.JSON,
        )

        return patch_response

    @allure.step("Build guardrails patch payload")
    def build_guardrails_patch_payload(
        self,
        workflow_uuid: str,
        guardrails_config: str,
        input_rails: str,
    ) -> dict[str, Any]:
        """Build patch payload to enable guardrails on an existing workflow.

        This method fetches the current workflow state, updates the OpenAI node
        with guardrails configuration, and returns a patch payload.

        Args:
            workflow_uuid: UUID of the workflow to update
            guardrails_config: YAML configuration string for guardrails
            input_rails: CoLang input rails string

        Returns:
            Dictionary containing workflowGraph and uiDefinition with guardrails enabled
        """
        # Get current workflow state
        workflow_state = self.get_workflow(workflow_uuid)
        workflow_graph = workflow_state.get("workflowGraph")
        assert workflow_graph, "Workflow graph must be present before setting up guardrails."

        # Update the OpenAI node configuration with guardrails
        nodes = workflow_graph.get("nodes", [])
        assert len(nodes) > 0, "Workflow should have at least one node"

        # Find the OpenAI service node and update its configuration
        for node in nodes:
            if node.get("node_def_id") == "opaque.agent.openai_service.v1":
                # Enable guardrails in the configuration
                node["configuration"]["guardrails_enabled"] = True

                # Add guardrail object at node level (not inside configuration)
                node["guardrail"] = {
                    "config": guardrails_config,  # YAML configuration string
                    "input_flow": input_rails,  # CoLang input rails string
                    "kind": "nemo",
                    "output_flow": "",
                }
                break

        # Build patch payload
        guardrails_patch_payload = {
            "workflowGraph": workflow_graph,
            "uiDefinition": workflow_state.get("uiDefinition", {}),
        }

        allure.attach(
            json.dumps(guardrails_patch_payload, indent=2),
            name="guardrails_patch_payload",
            attachment_type=allure.attachment_type.JSON,
        )

        return guardrails_patch_payload

    @allure.step("Patch workflow with guardrails configuration")
    def patch_workflow_with_guardrails(
        self,
        workflow_uuid: str,
        guardrails_config: str,
        input_rails: str,
    ) -> dict[str, Any]:
        """Patch workflow to enable guardrails configuration.

        Args:
            workflow_uuid: UUID of the workflow to patch
            guardrails_config: YAML configuration string for guardrails
            input_rails: CoLang input rails string

        Returns:
            Dictionary containing patched workflow response with guardrails enabled
        """
        guardrails_patch_payload = self.build_guardrails_patch_payload(
            workflow_uuid=workflow_uuid,
            guardrails_config=guardrails_config,
            input_rails=input_rails,
        )

        guardrails_patch_response = self.patch_workflow(workflow_uuid, guardrails_patch_payload)
        assert "workflowGraph" in guardrails_patch_response

        # Verify guardrails is enabled
        updated_nodes = guardrails_patch_response.get("workflowGraph", {}).get("nodes", [])
        assert len(updated_nodes) > 0, "Workflow should have at least one node"
        node = updated_nodes[0]
        node_config = node.get("configuration", {})
        assert node_config.get("guardrails_enabled") is True, "Guardrails should be enabled"
        assert "guardrail" in node, "Guardrail object should be present at node level"

        return guardrails_patch_response
