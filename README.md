# dbt MCP Server
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/11137/badge)](https://www.bestpractices.dev/projects/11137)

This MCP (Model Context Protocol) server provides local tools to interact with dbt. This version is optimized for **local development** and uses your local dbt installation and metricflow CLI without requiring any cloud authentication.

**Key Features:**
- 🏠 **Local-only operation** - No cloud authentication required
- 🔧 **dbt CLI tools** - Run dbt commands locally
- 📊 **Local semantic layer** - Query metrics using your local `mf` CLI
- 🚀 **Easy setup** - Just point to your dbt project directory

Read our documentation [here](https://docs.getdbt.com/docs/dbt-ai/about-mcp) to learn more. [This](https://docs.getdbt.com/blog/introducing-dbt-mcp-server) blog post provides more details for what is possible with the dbt MCP server.

## Feedback

If you have comments or questions, create a GitHub Issue or join us in [the community Slack](https://www.getdbt.com/community/join-the-community) in the `#tools-dbt-mcp` channel.


## Architecture

The dbt MCP server architecture allows for your agent to connect to a variety of tools.

![architecture diagram of the dbt MCP server](https://raw.githubusercontent.com/dbt-labs/dbt-mcp/refs/heads/main/docs/d2.png)

## Local Semantic Layer

The dbt MCP server uses a **local-only semantic layer** implementation that works directly with your local dbt project and the `mf` CLI. No cloud authentication required!

### Quick Setup

1. **Set your dbt project directory:**
   ```bash
   export DBT_PROJECT_DIR=/path/to/your/dbt/project
   ```

2. **Ensure you have the `mf` CLI installed** (comes with dbt-core 1.6+):
   ```bash
   # Test that mf CLI works
   cd /path/to/your/dbt/project
   mf list metrics
   ```

3. **Run the MCP server:**
   ```bash
   python -m src.dbt_mcp.main
   ```

### Available Tools
- **List Metrics** - See all available metrics in your semantic models
- **Get Dimensions** - Get dimensions for specific metrics
- **Get Entities** - Get entities for specific metrics
- **Query Metrics** - Query metric data with grouping and filtering
- **Compile SQL** - Generate SQL for metric queries without executing

See [Local Semantic Layer Documentation](./docs/local_semantic_layer.md) for more details.

## Examples

Commonly, you will connect the dbt MCP server to an agent product like Claude or Cursor. However, if you are interested in creating your own agent, check out [the examples directory](https://github.com/dbt-labs/dbt-mcp/tree/main/examples) for how to get started.

## Contributing

Read `CONTRIBUTING.md` for instructions on how to get involved!
