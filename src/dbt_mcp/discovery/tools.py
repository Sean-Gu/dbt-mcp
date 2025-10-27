import logging
from collections.abc import Sequence
from typing import List, Optional

from mcp.server.fastmcp import FastMCP

from dbt_mcp.discovery.local_query_wrapper import QueryAPIWrapper
from dbt_mcp.prompts.prompts import get_prompt
from dbt_mcp.tools.annotations import create_tool_annotations
from dbt_mcp.tools.definitions import ToolDefinition
from dbt_mcp.tools.register import register_tools
from dbt_mcp.tools.tool_names import ToolName

logger = logging.getLogger(__name__)


def create_local_discovery_tool_definitions(
    project_path: str,
) -> list[ToolDefinition]:
    """Create tool definitions for local discovery using QueryAPIWrapper."""

    query_wrapper = QueryAPIWrapper(project_path)

    def get_model_info(model_name: str) -> str:
        """Get detailed information about a dbt model."""
        return query_wrapper.get_model_info(model_name)

    def get_column_info(model_name: str, column_name: str) -> str:
        """Get detailed information about a column in a dbt model."""
        return query_wrapper.get_column_info(model_name, column_name)

    return [
        ToolDefinition(
            description="Get detailed information about a dbt model including schema, columns, and metadata.",
            fn=get_model_info,
            annotations=create_tool_annotations(
                title="Get Model Info",
                read_only_hint=True,
                destructive_hint=False,
                idempotent_hint=True,
            ),
        ),
        ToolDefinition(
            description="Get detailed information about a specific column in a dbt model including data type and description.",
            fn=get_column_info,
            annotations=create_tool_annotations(
                title="Get Column Info",
                read_only_hint=True,
                destructive_hint=False,
                idempotent_hint=True,
            ),
        ),
    ]


def register_local_discovery_tools(
    dbt_mcp: FastMCP,
    project_path: str,
    exclude_tools: Sequence[ToolName] = [],
) -> None:
    """Register local discovery tools that use QueryAPIWrapper."""
    register_tools(
        dbt_mcp,
        create_local_discovery_tool_definitions(project_path),
        exclude_tools,
    )
