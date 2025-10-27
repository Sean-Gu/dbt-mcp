from enum import Enum

from dbt_mcp.tools.tool_names import ToolName


class Toolset(Enum):
    # SQL = "sql"  # Commented out - cloud-based
    SEMANTIC_LAYER = "semantic_layer"
    DISCOVERY = "discovery"
    # DBT_CLI = "dbt_cli"  # Disabled - tools commented out in server.py
    # ADMIN_API = "admin_api"  # Commented out - cloud-based
    # DBT_CODEGEN = "dbt_codegen"  # Commented out - can be re-enabled if needed
    DBT_LSP = "dbt_lsp"


# proxied_tools: set[Literal[ToolName.TEXT_TO_SQL, ToolName.EXECUTE_SQL]] = set(
#     [
#         ToolName.TEXT_TO_SQL,
#         ToolName.EXECUTE_SQL,
#     ]
# )

# Since SQL tools are commented out, proxied_tools is empty
proxied_tools: set = set()

toolsets = {
    # Toolset.SQL: {  # Commented out - cloud-based tools
    #     ToolName.TEXT_TO_SQL,
    #     ToolName.EXECUTE_SQL,
    # },
    Toolset.SEMANTIC_LAYER: {
        ToolName.LIST_METRICS,
        ToolName.GET_DIMENSIONS,
        ToolName.GET_ENTITIES,
        ToolName.QUERY_METRICS,
        ToolName.GET_METRICS_COMPILED_SQL,
        # Moved from DISCOVERY toolset
        ToolName.GET_METRIC_INFO,
        # Merged tools (no longer needed as separate tools)
        # ToolName.GET_METRIC_DIMENSIONS,
        # ToolName.GET_METRIC_ENTITIES,
        # ToolName.GET_AVAILABLE_METRICS,
        # ToolName.EXECUTE_METRIC_QUERY,
    },
    Toolset.DISCOVERY: {
        ToolName.GET_MODEL_INFO,
        ToolName.GET_COLUMN_INFO,
    },
    # Toolset.DBT_CLI: {  # Commented out - can be re-enabled if needed
    #     ToolName.BUILD,
    #     ToolName.COMPILE,
    #     ToolName.DOCS,
    #     ToolName.LIST,
    #     ToolName.PARSE,
    #     ToolName.RUN,
    #     ToolName.TEST,
    #     ToolName.SHOW,
    # },
    # Toolset.ADMIN_API: {  # Commented out - cloud-based tools
    #     ToolName.LIST_JOBS,
    #     ToolName.GET_JOB_DETAILS,
    #     ToolName.TRIGGER_JOB_RUN,
    #     ToolName.LIST_JOBS_RUNS,
    #     ToolName.GET_JOB_RUN_DETAILS,
    #     ToolName.CANCEL_JOB_RUN,
    #     ToolName.RETRY_JOB_RUN,
    #     ToolName.LIST_JOB_RUN_ARTIFACTS,
    #     ToolName.GET_JOB_RUN_ARTIFACT,
    #     ToolName.GET_JOB_RUN_ERROR,
    # },
    # Toolset.DBT_CODEGEN: {  # Commented out - can be re-enabled if needed
    #     ToolName.GENERATE_SOURCE,
    #     ToolName.GENERATE_MODEL_YAML,
    #     ToolName.GENERATE_STAGING_MODEL,
    # },
    Toolset.DBT_LSP: {
        ToolName.GET_COLUMN_LINEAGE,
    },
}
