# Semantic Layer Implementation

This document describes how to use the semantic layer implementation that uses the metricflow CLI.

## Overview

The semantic layer implementation allows you to use dbt's semantic layer capabilities without connecting to dbt Cloud. It directly uses the `mf` CLI that's installed with dbt to query metrics and compile SQL.

**Note**: This is now the only semantic layer implementation in dbt MCP. The previous dbt Cloud implementation has been removed.

## Prerequisites

1. A local dbt project with semantic models and metrics defined
2. The `mf` CLI installed (comes with dbt-core 1.6+)
3. Properly configured dbt project with semantic models

## Configuration

To use the semantic layer:

1. Set the `DBT_PROJECT_DIR` environment variable to point to your dbt project directory

Example:
```bash
export DBT_PROJECT_DIR=/path/to/your/dbt/project
```

## How It Works

The implementation works by:

1. Detecting that you have a local dbt project path (`DBT_PROJECT_DIR`)
2. Automatically registering the semantic layer tools
3. Running `mf` CLI commands in your project directory to perform operations

## Available Tools

The semantic layer provides the following tools:

1. **List Metrics** - List all available metrics in your semantic models
2. **Get Dimensions** - Get dimensions for specific metrics
3. **Get Entities** - Get entities for specific metrics
4. **Query Metrics** - Query metric data
5. **Compile SQL** - Compile SQL for a given metric query without executing it

## Implementation Details

The implementation is found in:
- [src/dbt_mcp/semantic_layer/local_client.py](../src/dbt_mcp/semantic_layer/local_client.py) - Contains the client implementation
- [src/dbt_mcp/semantic_layer/local_tools.py](../src/dbt_mcp/semantic_layer/local_tools.py) - Contains the tool registration code

The implementation executes `mf` CLI commands in your local project directory.

## Example Usage

Once configured, you can use the semantic layer tools:

1. List available metrics:
   ```
   List all metrics in the semantic model
   ```

2. Query metrics:
   ```
   Query the revenue metric grouped by day
   ```

3. Compile SQL:
   ```
   Show me the SQL that would be generated for querying revenue by day
   ```

## Troubleshooting

If you're having issues with the semantic layer:

1. Verify that your dbt project directory is correctly set with `DBT_PROJECT_DIR`
2. Check that you can run `mf` commands manually in your project directory:
   ```bash
   cd /path/to/your/dbt/project
   mf list metrics
   ```
3. Ensure your semantic models and metrics are properly defined