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

    def get_metric_info(metric_name: str) -> str:
        """Get detailed information about a metric."""
        return query_wrapper.get_metric_info(metric_name)

    def get_metric_dimensions(metric_name: str) -> str:
        """Get available dimensions for a metric."""
        return query_wrapper.get_metric_dimensions(metric_name)

    def get_metric_entities(metric_name: str) -> str:
        """Get available entities for a metric."""
        return query_wrapper.get_metric_entities(metric_name)

    def get_available_metrics() -> str:
        """Get list of all available metrics."""
        return query_wrapper.get_available_metrics()

    def execute_metric_query(
        metric_name: str,
        group_by: Optional[List[str]] = None,
        order: Optional[List[str]] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        limit: Optional[int] = None,
        explain: bool = False
    ) -> str:
        """Execute a MetricFlow query or get its SQL."""
        return query_wrapper.execute_query(
            metric_name=metric_name,
            group_by=group_by,
            order=order,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
            explain=explain
        )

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
        ToolDefinition(
            description="Get detailed information about a metric including definition, type, and configuration.",
            fn=get_metric_info,
            annotations=create_tool_annotations(
                title="Get Metric Info",
                read_only_hint=True,
                destructive_hint=False,
                idempotent_hint=True,
            ),
        ),
        ToolDefinition(
            description="Get all available dimensions for a specific metric that can be used for grouping and filtering.",
            fn=get_metric_dimensions,
            annotations=create_tool_annotations(
                title="Get Metric Dimensions",
                read_only_hint=True,
                destructive_hint=False,
                idempotent_hint=True,
            ),
        ),
        ToolDefinition(
            description="Get all available entities for a specific metric that can be used for grouping and filtering.",
            fn=get_metric_entities,
            annotations=create_tool_annotations(
                title="Get Metric Entities",
                read_only_hint=True,
                destructive_hint=False,
                idempotent_hint=True,
            ),
        ),
        ToolDefinition(
            description="Get a list of all available metrics in the semantic layer with their basic information.",
            fn=get_available_metrics,
            annotations=create_tool_annotations(
                title="Get Available Metrics",
                read_only_hint=True,
                destructive_hint=False,
                idempotent_hint=True,
            ),
        ),
        ToolDefinition(
            description="Execute a MetricFlow query to get data or SQL. Can group by dimensions, filter by time, and order results.",
            fn=execute_metric_query,
            annotations=create_tool_annotations(
                title="Execute Metric Query",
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
