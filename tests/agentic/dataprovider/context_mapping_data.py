"""Context-mapping workflow payload and execution data for MCP execution_context validation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from tests.agentic.dataprovider.scbx_flow_data import (
    SCBX_AGENT_GOAL,
    SCBX_EMPLOYEE_INFO_TOOL_DESCRIPTION,
    SCBX_HR_DATA_TOOL_DESCRIPTION,
    SCBX_POLICY_RETRIEVER_DESCRIPTION,
)

WORKSPACE_NAME_PREFIX = "qa-context-mapping-workspace"
WORKFLOW_NAME_PREFIX = "qa-context-mapping-workflow"

CONTEXT_MAPPING_OPENAPI_BASE_URL = "https://scbx-query-executor.product-test-opaque-dev.dev-westus.dataplane.opaque-int.com"
CONTEXT_MAPPING_OPENAPI_SPEC_URL = (
    "https://scbx-query-executor.product-test-opaque-dev.dev-westus.dataplane.opaque-int.com/openapi.json"
)
CONTEXT_MAPPING_CONFIG = """[
  {
    "tool_name": "post_v1_execute_query",
    "from_context_path": "execution_context",
    "inject": {
      "into": "root",
      "field_name": "execution_context"
    },
    "_ui_data_type": "object",
    "_ui_endpoint": "POST /api/v1/execute-query"
  }
]"""


@dataclass(frozen=True)
class ContextMappingCase:
    """Single context-mapping execution case."""

    case_id: str
    prompt: str
    request_context: dict[str, str]


@dataclass(frozen=True)
class ContextMappingWorkflowDefinition:
    """Payload plus generated node ids required by the UI test."""

    workflow_payload: dict[str, Any]
    agent_instance_id: str
    mcp_instance_id: str


CONTEXT_MAPPING_INJECTION_CASE = ContextMappingCase(
    case_id="TC-11",
    prompt="Hey",
    request_context={"email_id": "john.doe@scb.co.th"},
)

CONTEXT_MAPPING_RBAC_EMPLOYEE_CASE = ContextMappingCase(
    case_id="TC-12",
    prompt="List all employees in the employee directory.",
    request_context={"email_id": "john.doe@scb.co.th", "role": "EMPLOYEE"},
)


def build_context_mapping_workflow_payload(
    llm_service_api_key: str,
    azure_ai_retriever_api_key: str,
    postgres_db_password: str,
) -> ContextMappingWorkflowDefinition:
    """Build workflow payload for MCP execution_context mapping validation."""

    llm_instance_id = str(uuid4())
    hr_data_instance_id = str(uuid4())
    policy_instance_id = str(uuid4())
    employee_info_instance_id = str(uuid4())
    agent_instance_id = str(uuid4())

    workflow_graph: dict[str, Any] = {
        "nodes": [
            {
                "node_def_id": "opaque.agent.agent.v1",
                "instance_id": agent_instance_id,
                "name": "Agent",
                "configuration": {
                    "tool_description": "",
                    "agent_goal": SCBX_AGENT_GOAL,
                    "llm_connector": llm_instance_id,
                    "tools": [
                        policy_instance_id,
                        hr_data_instance_id,
                        employee_info_instance_id,
                    ],
                },
                "mode": "io_mode",
            },
        ],
        "tool_nodes": [
            {
                "node_def_id": "opaque.agent.azure_llm_service.v1",
                "instance_id": llm_instance_id,
                "name": "Azure LLM Service",
                "configuration": {
                    "guardrails_enabled": False,
                    "url": "https://dev-westus-azure-openai.cognitiveservices.azure.com",
                    "api_version": "2024-12-01-preview",
                    "model": "gpt-4o",
                    "temperature": 0.7,
                    "api_key": llm_service_api_key,
                    "context_prompt": "",
                },
                "mode": "tool_mode",
            },
            {
                "node_def_id": "opaque.agent.azure_ai_retriever.v1",
                "instance_id": policy_instance_id,
                "name": "Azure AI Search Retriever",
                "configuration": {
                    "guardrails_enabled": False,
                    "api_key": azure_ai_retriever_api_key,
                    "api_version": "2024-07-01",
                    "index_name": "thai-labour-policies-v2",
                    "search_service_name": "opaque-solutions-demo",
                    "top_k": 5,
                    "filter": None,
                    "content_key": "policy",
                    "tool_description": SCBX_POLICY_RETRIEVER_DESCRIPTION,
                },
                "mode": "tool_mode",
            },
            {
                "node_def_id": "opaque.agent.postgres.v1",
                "instance_id": hr_data_instance_id,
                "name": "PostgreSQL Connector",
                "configuration": {
                    "host": "10.125.0.4",
                    "port": "5432",
                    "database": "hr_data20260206",
                    "user": "opaqueadmin",
                    "password": postgres_db_password,
                    "sslmode": "require",
                    "connect_timeout_sec": "5",
                    "max_pool_size": "5",
                    "default_row_limit": "1000",
                    "tool_description": SCBX_HR_DATA_TOOL_DESCRIPTION,
                },
                "mode": "tool_mode",
            },
            {
                "node_def_id": "opaque.agent.mcp.v1",
                "instance_id": employee_info_instance_id,
                "name": "MCP Tool",
                "configuration": {
                    "openapi_spec_url": CONTEXT_MAPPING_OPENAPI_SPEC_URL,
                    "openapi_spec": None,
                    "openapi_base_url": CONTEXT_MAPPING_OPENAPI_BASE_URL,
                    "context_mapping": CONTEXT_MAPPING_CONFIG,
                    "cmd": "mcp_openapi_proxy",
                    "args_json": "[]",
                    "env_json": "{}",
                    "startup_timeout_ms": "10000",
                    "call_timeout_ms": "30000",
                    "tool_description": SCBX_EMPLOYEE_INFO_TOOL_DESCRIPTION,
                },
                "mode": "tool_mode",
            },
        ],
        "edges": [
            {
                "from": {
                    "node": agent_instance_id,
                    "link": "output",
                },
                "to": {
                    "node": "opaque.node.end.v1",
                    "link": "results",
                },
            },
            {
                "from": {
                    "node": "opaque.node.start.v1",
                    "link": "results",
                },
                "to": {
                    "node": agent_instance_id,
                    "link": "prompt",
                },
            },
        ],
        "mode": "dev",
    }

    ui_definition = {
        "nodes": [
            {
                "instance_id": "opaque.node.start.v1",
                "X_pos": 0,
                "Y_pos": 0,
            },
            {
                "instance_id": agent_instance_id,
                "X_pos": 617.0944680211678,
                "Y_pos": -352.20553197883225,
            },
            {
                "instance_id": llm_instance_id,
                "X_pos": 287.604698057155,
                "Y_pos": 114.56055743215501,
            },
            {
                "instance_id": policy_instance_id,
                "X_pos": 616.3960019601245,
                "Y_pos": 113.5460019601245,
            },
            {
                "instance_id": hr_data_instance_id,
                "X_pos": 940.3320227583795,
                "Y_pos": 160.08202275837954,
            },
            {
                "instance_id": "opaque.node.end.v1",
                "X_pos": 1393.9,
                "Y_pos": -339.15000000000003,
            },
            {
                "instance_id": employee_info_instance_id,
                "X_pos": 1223.2556073425744,
                "Y_pos": 6.205997967574234,
            },
        ],
    }

    return ContextMappingWorkflowDefinition(
        workflow_payload={
            "workflowGraph": workflow_graph,
            "uiDefinition": ui_definition,
        },
        agent_instance_id=agent_instance_id,
        mcp_instance_id=employee_info_instance_id,
    )
