import logging
from collections.abc import Sequence
from typing import List, Optional, Union

from dbtsl.api.shared.query_params import GroupByParam
from mcp.server.fastmcp import FastMCP

from dbt_mcp.discovery.local_query_wrapper import QueryAPIWrapper
from dbt_mcp.prompts.prompts import get_prompt
from dbt_mcp.semantic_layer.local_client import (
    LocalSemanticLayerFetcher,
)
from dbt_mcp.semantic_layer.types import (
    DimensionToolResponse,
    EntityToolResponse,
    GetMetricsCompiledSqlSuccess,
    MetricToolResponse,
    OrderByParam,
    QueryMetricsSuccess,
)
from dbt_mcp.tools.annotations import create_tool_annotations
from dbt_mcp.tools.definitions import ToolDefinition
from dbt_mcp.tools.register import register_tools
from dbt_mcp.tools.tool_names import ToolName

logger = logging.getLogger(__name__)


def create_local_sl_tool_definitions(
    project_path: str,
) -> list[ToolDefinition]:
    """
    Create tool definitions for the local semantic layer implementation.

    Args:
        project_path: Path to the dbt project directory

    Returns:
        List of tool definitions
    """
    semantic_layer_fetcher = LocalSemanticLayerFetcher(project_path=project_path)
    query_wrapper = QueryAPIWrapper(project_path)

    async def list_metrics(search: Optional[str] = None) -> List[MetricToolResponse]:
        """
        List available metrics.
        Combines functionality from both list_metrics and get_available_metrics.
        """
        return await semantic_layer_fetcher.list_metrics(search=search)

    async def get_dimensions(
        metrics: List[str], search: Optional[str] = None
    ) -> List[DimensionToolResponse]:
        """
        Get dimensions for the given metrics.
        Combines functionality from both get_dimensions and get_metric_dimensions.
        """
        return await semantic_layer_fetcher.get_dimensions(
            metrics=metrics, search=search
        )

    async def get_entities(
        metrics: List[str], search: Optional[str] = None
    ) -> List[EntityToolResponse]:
        """
        Get entities for the given metrics.
        Combines functionality from both get_entities and get_metric_entities.
        """
        return await semantic_layer_fetcher.get_entities(metrics=metrics, search=search)

    async def query_metrics(
        metrics: List[str],
        group_by: Optional[List[GroupByParam]] = None,
        order_by: Optional[List[OrderByParam]] = None,
        where: Optional[str] = None,
        limit: Optional[int] = None,
        explain: bool = False,
    ) -> str:
        """
        Query metrics using the local metricflow CLI.
        Combines functionality from both query_metrics and execute_metric_query.
        """
        if explain:
            # Get compiled SQL instead of executing the query
            result = await semantic_layer_fetcher.get_metrics_compiled_sql(
                metrics=metrics,
                group_by=group_by,
                order_by=order_by,
                where=where,
                limit=limit,
            )
            if isinstance(result, GetMetricsCompiledSqlSuccess):
                return result.sql
            else:
                return result.error
        else:
            # Execute the query
            result = await semantic_layer_fetcher.query_metrics(
                metrics=metrics,
                group_by=group_by,
                order_by=order_by,
                where=where,
                limit=limit,
            )
            if isinstance(result, QueryMetricsSuccess):
                return result.result
            else:
                return result.error

    async def get_metrics_compiled_sql(
        metrics: List[str],
        group_by: Optional[List[GroupByParam]] = None,
        order_by: Optional[List[OrderByParam]] = None,
        where: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> str:
        """
        Get compiled SQL for the given metrics and parameters.
        """
        result = await semantic_layer_fetcher.get_metrics_compiled_sql(
            metrics=metrics,
            group_by=group_by,
            order_by=order_by,
            where=where,
            limit=limit,
        )
        if isinstance(result, GetMetricsCompiledSqlSuccess):
            return result.sql
        else:
            return result.error

    def get_metric_info(metric_name: str) -> str:
        """Get detailed information about a metric."""
        return query_wrapper.get_metric_info(metric_name)

    return [
        ToolDefinition(
            description=get_prompt("semantic_layer/list_metrics"),
            fn=list_metrics,
            annotations=create_tool_annotations(
                title="List Metrics",
                read_only_hint=True,
                destructive_hint=False,
                idempotent_hint=True,
            ),
        ),
        ToolDefinition(
            description=get_prompt("semantic_layer/get_dimensions"),
            fn=get_dimensions,
            annotations=create_tool_annotations(
                title="Get Dimensions",
                read_only_hint=True,
                destructive_hint=False,
                idempotent_hint=True,
            ),
        ),
        ToolDefinition(
            description=get_prompt("semantic_layer/get_entities"),
            fn=get_entities,
            annotations=create_tool_annotations(
                title="Get Entities",
                read_only_hint=True,
                destructive_hint=False,
                idempotent_hint=True,
            ),
        ),
        ToolDefinition(
            description="Query metrics or get compiled SQL. Set explain=True to get SQL.",
            fn=query_metrics,
            annotations=create_tool_annotations(
                title="Query Metrics",
                read_only_hint=True,
                destructive_hint=False,
                idempotent_hint=True,
            ),
        ),
        ToolDefinition(
            description=get_prompt("semantic_layer/get_metrics_compiled_sql"),
            fn=get_metrics_compiled_sql,
            annotations=create_tool_annotations(
                title="Compile SQL",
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
    ]


def register_local_sl_tools(
    dbt_mcp: FastMCP,
    project_path: str,
    exclude_tools: Sequence[ToolName] = [],
) -> None:
    """
    Register local semantic layer tools with the MCP server.

    Args:
        dbt_mcp: The MCP server instance
        project_path: Path to the dbt project directory
        exclude_tools: List of tools to exclude from registration
    """
    register_tools(
        dbt_mcp,
        create_local_sl_tool_definitions(project_path),
        exclude_tools,
    )