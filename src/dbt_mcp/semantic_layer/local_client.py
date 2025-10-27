import json
import subprocess
from typing import Any, List, Optional
import pyarrow as pa
from dbtsl.api.shared.query_params import GroupByParam, OrderByMetric, OrderByGroupBy
import pandas as pd
from io import StringIO
from collections.abc import Callable

from dbt_mcp.config.config_providers import ConfigProvider, SemanticLayerConfig
from dbt_mcp.errors import SemanticLayerToolCallError, InvalidParameterError
from dbt_mcp.semantic_layer.types import (
    DimensionToolResponse,
    EntityToolResponse,
    MetricToolResponse,
    OrderByParam,
    QueryMetricsError,
    QueryMetricsResult,
    QueryMetricsSuccess,
    GetMetricsCompiledSqlError,
    GetMetricsCompiledSqlResult,
    GetMetricsCompiledSqlSuccess,
)

def DEFAULT_RESULT_FORMATTER(table: pa.Table) -> str:
    return table.to_pandas().to_json(orient="records", indent=2)


class SemanticLayerClientProtocol:
    def session(self): ...

    def query(
        self,
        metrics: List[str],
        group_by: Optional[List[GroupByParam | str]] = None,
        limit: Optional[int] = None,
        order_by: Optional[List[str | OrderByGroupBy | OrderByMetric]] = None,
        where: Optional[List[str]] = None,
        read_cache: bool = True,
    ) -> pa.Table: ...

    def compile_sql(
        self,
        metrics: List[str],
        group_by: Optional[List[str]] = None,
        limit: Optional[int] = None,
        order_by: Optional[List[str | OrderByGroupBy | OrderByMetric]] = None,
        where: Optional[List[str]] = None,
        read_cache: bool = True,
    ) -> str: ...


class LocalSemanticLayerClient(SemanticLayerClientProtocol):
    """
    A local implementation of the SemanticLayerClientProtocol that uses
    the metricflow CLI instead of the dbt Cloud semantic layer.
    """

    def __init__(self, project_path: str):
        """
        Initialize the local semantic layer client.

        Args:
            project_path: Path to the dbt project directory
        """
        self.project_path = project_path

    def session(self):
        """
        Context manager for the client session.
        For the local client, this is a no-op.
        """
        class SessionContextManager:
            def __enter__(self):
                return self
            
            def __exit__(self, exc_type, exc_val, exc_tb):
                pass
        
        return SessionContextManager()

    def _run_metricflow_command(self, command: List[str]) -> dict:
        """
        Run a metricflow command and return the parsed JSON output.

        Args:
            command: The metricflow command to run as a list of arguments

        Returns:
            Parsed JSON output from the command
        """
        try:
            # Run the metricflow command
            result = subprocess.run(
                command,
                cwd=self.project_path,
                capture_output=True,
                text=True,
                check=True
            )
            
            # Parse the JSON output
            return json.loads(result.stdout)
        except subprocess.CalledProcessError as e:
            raise SemanticLayerToolCallError(f"Error running metricflow command: {e.stderr}")
        except json.JSONDecodeError as e:
            raise SemanticLayerToolCallError(f"Error parsing metricflow output as JSON: {e}")

    def query(
        self,
        metrics: List[str],
        group_by: Optional[List[GroupByParam | str]] = None,
        limit: Optional[int] = None,
        order_by: Optional[List[str | OrderByGroupBy | OrderByMetric]] = None,
        where: Optional[List[str]] = None,
        read_cache: bool = True,
    ) -> pa.Table:
        """
        Query metrics using the local metricflow CLI.

        Args:
            metrics: List of metric names to query
            group_by: List of group by parameters (dimensions/entities with optional grain)
            limit: Optional limit for number of results
            order_by: List of order by parameters
            where: Optional SQL WHERE clause to filter results
            read_cache: Whether to read from cache (ignored for local implementation)

        Returns:
            PyArrow Table with the query results
        """
        command = ["mf", "query", "--metrics", ",".join(metrics)]
        
        # Add group by parameters
        if group_by:
            group_by_names = []
            for gb in group_by:
                if isinstance(gb, str):
                    group_by_names.append(gb)
                elif isinstance(gb, GroupByParam):
                    if gb.grain:
                        group_by_names.append(f"{gb.name}__{gb.grain}")
                    else:
                        group_by_names.append(gb.name)
            command.extend(["--group-by", ",".join(group_by_names)])
        
        # Add where clause
        if where:
            command.extend(["--where", " AND ".join(where)])
        
        # Add limit
        if limit:
            command.extend(["--limit", str(limit)])
        
        # Add order by parameters
        if order_by:
            order_by_specs = []
            for ob in order_by:
                if isinstance(ob, str):
                    order_by_specs.append(ob)
                elif isinstance(ob, OrderByMetric):
                    direction = "DESC" if ob.descending else "ASC"
                    order_by_specs.append(f"{ob.name}__{direction}")
                elif isinstance(ob, OrderByGroupBy):
                    direction = "DESC" if ob.descending else "ASC"
                    if ob.grain:
                        order_by_specs.append(f"{ob.name}__{ob.grain}__{direction}")
                    else:
                        order_by_specs.append(f"{ob.name}__{direction}")
            command.extend(["--order", ",".join(order_by_specs)])
        
        # Get results as CSV for easier processing
        command.extend(["--csv"])
        
        try:
            result = subprocess.run(
                command,
                cwd=self.project_path,
                capture_output=True,
                text=True,
                check=True
            )
            
            # Convert CSV output to PyArrow table
            df = pd.read_csv(StringIO(result.stdout))
            return pa.Table.from_pandas(df)
        except subprocess.CalledProcessError as e:
            raise SemanticLayerToolCallError(f"Error running metricflow query: {e.stderr}")
        except Exception as e:
            raise SemanticLayerToolCallError(f"Error processing query results: {e}")

    def compile_sql(
        self,
        metrics: List[str],
        group_by: Optional[List[str]] = None,
        limit: Optional[int] = None,
        order_by: Optional[List[str | OrderByGroupBy | OrderByMetric]] = None,
        where: Optional[List[str]] = None,
        read_cache: bool = True,
    ) -> str:
        """
        Compile SQL for the given metrics and parameters using the local metricflow CLI.

        Args:
            metrics: List of metric names to get compiled SQL for
            group_by: List of group by parameters (dimensions/entities with optional grain)
            limit: Optional limit for number of results
            order_by: List of order by parameters
            where: Optional SQL WHERE clause to filter results
            read_cache: Whether to read from cache (ignored for local implementation)

        Returns:
            Compiled SQL string
        """
        command = ["mf", "query", "--metrics", ",".join(metrics), "--explain"]

        # Add group by parameters
        if group_by:
            command.extend(["--group-by", ",".join(group_by)])

        # Add where clause
        if where:
            command.extend(["--where", " AND ".join(where)])

        # Add limit
        if limit:
            command.extend(["--limit", str(limit)])

        # Add order by parameters
        if order_by:
            order_by_specs = []
            for ob in order_by:
                if isinstance(ob, str):
                    order_by_specs.append(ob)
                elif isinstance(ob, OrderByMetric):
                    direction = "DESC" if ob.descending else "ASC"
                    order_by_specs.append(f"{ob.name}__{direction}")
                elif isinstance(ob, OrderByGroupBy):
                    direction = "DESC" if ob.descending else "ASC"
                    if ob.grain:
                        order_by_specs.append(f"{ob.name}__{ob.grain}__{direction}")
                    else:
                        order_by_specs.append(f"{ob.name}__{direction}")
            command.extend(["--order", ",".join(order_by_specs)])

        try:
            # Run the metricflow command (don't expect JSON, parse text output)
            result = subprocess.run(
                command,
                cwd=self.project_path,
                capture_output=True,
                text=True,
                check=True
            )

            # Parse the human-readable output to extract SQL
            lines = result.stdout.strip().split('\n')
            sql_lines = []
            sql_started = False

            for line in lines:
                # Look for the line that indicates SQL output starts
                if "🔎 SQL" in line or "SQL:" in line:
                    sql_started = True
                    continue

                # Once we've found the SQL section, collect all lines until we hit another emoji or section
                if sql_started:
                    if line.strip() and not line.startswith('🟢') and not line.startswith('✔'):
                        sql_lines.append(line)

            if sql_lines:
                return '\n'.join(sql_lines).strip()
            else:
                raise SemanticLayerToolCallError("Unable to extract SQL from metricflow output")

        except subprocess.CalledProcessError as e:
            raise SemanticLayerToolCallError(f"Error running metricflow command: {e.stderr}")
        except Exception as e:
            raise SemanticLayerToolCallError(f"Error parsing metricflow output: {e}")


class LocalSemanticLayerClientProvider:
    """
    Provider for the local semantic layer client.
    """
    
    def __init__(self, project_path: str):
        self.project_path = project_path

    async def get_client(self) -> SemanticLayerClientProtocol:
        return LocalSemanticLayerClient(project_path=self.project_path)


class LocalSemanticLayerFetcher:
    """
    Local implementation of the SemanticLayerFetcher that works with the local
    metricflow CLI instead of the dbt Cloud semantic layer.
    """
    
    def __init__(self, project_path: str):
        self.project_path = project_path
        self.client = LocalSemanticLayerClient(project_path=project_path)
        self.entities_cache: dict[str, list[EntityToolResponse]] = {}
        self.dimensions_cache: dict[str, list[DimensionToolResponse]] = {}

    async def list_metrics(self, search: Optional[str] = None) -> List[MetricToolResponse]:
        """
        List available metrics using the local metricflow CLI.

        Args:
            search: Optional search term to filter metrics

        Returns:
            List of available metrics
        """
        command = ["mf", "list", "metrics"]

        try:
            # Run the metricflow command (don't use _run_metricflow_command as it expects JSON)
            result = subprocess.run(
                command,
                cwd=self.project_path,
                capture_output=True,
                text=True,
                check=True
            )

            # Parse the human-readable output
            metrics = []
            lines = result.stdout.strip().split('\n')

            # Look for lines that start with bullet points (•) which contain metric info
            for line in lines:
                line = line.strip()
                if line.startswith('•'):
                    # Extract metric name (everything before the first colon)
                    if ':' in line:
                        metric_name = line[1:].split(':')[0].strip()
                        dimensions_part = line.split(':', 1)[1].strip() if ':' in line else ""

                        # Filter by search term if provided
                        if search:
                            if search.lower() in metric_name.lower():
                                metrics.append(MetricToolResponse(
                                    name=metric_name,
                                    type="metric",  # Default type since mf doesn't provide this
                                    label=metric_name,
                                    description=f"Available dimensions: {dimensions_part}",
                                    metadata=dimensions_part
                                ))
                        else:
                            metrics.append(MetricToolResponse(
                                name=metric_name,
                                type="metric",  # Default type since mf doesn't provide this
                                label=metric_name,
                                description=f"Available dimensions: {dimensions_part}",
                                metadata=dimensions_part
                            ))

            return metrics

        except subprocess.CalledProcessError as e:
            raise SemanticLayerToolCallError(f"Error running metricflow command: {e.stderr}")
        except Exception as e:
            raise SemanticLayerToolCallError(f"Error parsing metricflow output: {e}")

    async def get_dimensions(
        self, metrics: List[str], search: Optional[str] = None
    ) -> List[DimensionToolResponse]:
        """
        Get dimensions for the given metrics using the local metricflow CLI.

        Args:
            metrics: List of metric names
            search: Optional search term to filter dimensions

        Returns:
            List of dimensions for the given metrics
        """
        metrics_key = ",".join(sorted(metrics))
        if metrics_key not in self.dimensions_cache:
            command = ["mf", "list", "dimensions", "--metrics", ",".join(metrics)]

            try:
                # Run the metricflow command (don't use _run_metricflow_command as it expects JSON)
                result = subprocess.run(
                    command,
                    cwd=self.project_path,
                    capture_output=True,
                    text=True,
                    check=True
                )

                # Parse the human-readable output
                dimensions = []
                lines = result.stdout.strip().split('\n')

                # Look for lines that start with bullet points (•) which contain dimension names
                for line in lines:
                    line = line.strip()
                    if line.startswith('•'):
                        # Extract dimension name (everything after the bullet point)
                        dimension_name = line[1:].strip()

                        # Filter by search term if provided
                        if search:
                            if search.lower() in dimension_name.lower():
                                dimensions.append(DimensionToolResponse(
                                    name=dimension_name,
                                    type="dimension",  # Default type since mf doesn't provide this
                                    description=f"Dimension available for metrics: {', '.join(metrics)}",
                                    label=dimension_name,
                                    granularities=[]  # Would need additional parsing for this
                                ))
                        else:
                            dimensions.append(DimensionToolResponse(
                                name=dimension_name,
                                type="dimension",  # Default type since mf doesn't provide this
                                description=f"Dimension available for metrics: {', '.join(metrics)}",
                                label=dimension_name,
                                granularities=[]  # Would need additional parsing for this
                            ))

                self.dimensions_cache[metrics_key] = dimensions

            except subprocess.CalledProcessError as e:
                raise SemanticLayerToolCallError(f"Error running metricflow command: {e.stderr}")
            except Exception as e:
                raise SemanticLayerToolCallError(f"Error parsing metricflow output: {e}")

        return self.dimensions_cache[metrics_key]

    async def get_entities(
        self, metrics: List[str], search: Optional[str] = None
    ) -> List[EntityToolResponse]:
        """
        Get entities for the given metrics using the local metricflow CLI.

        Args:
            metrics: List of metric names
            search: Optional search term to filter entities

        Returns:
            List of entities for the given metrics
        """
        metrics_key = ",".join(sorted(metrics))
        if metrics_key not in self.entities_cache:
            command = ["mf", "list", "entities", "--metrics", ",".join(metrics)]

            try:
                # Run the metricflow command (don't use _run_metricflow_command as it expects JSON)
                result = subprocess.run(
                    command,
                    cwd=self.project_path,
                    capture_output=True,
                    text=True,
                    check=True
                )

                # Parse the human-readable output
                entities = []
                lines = result.stdout.strip().split('\n')

                # Look for lines that start with bullet points (•) which contain entity names
                for line in lines:
                    line = line.strip()
                    if line.startswith('•'):
                        # Extract entity name (everything after the bullet point)
                        entity_name = line[1:].strip()

                        # Filter by search term if provided
                        if search:
                            if search.lower() in entity_name.lower():
                                entities.append(EntityToolResponse(
                                    name=entity_name,
                                    type="entity",  # Default type since mf doesn't provide this
                                    description=f"Entity available for metrics: {', '.join(metrics)}"
                                ))
                        else:
                            entities.append(EntityToolResponse(
                                name=entity_name,
                                type="entity",  # Default type since mf doesn't provide this
                                description=f"Entity available for metrics: {', '.join(metrics)}"
                            ))

                self.entities_cache[metrics_key] = entities

            except subprocess.CalledProcessError as e:
                raise SemanticLayerToolCallError(f"Error running metricflow command: {e.stderr}")
            except Exception as e:
                raise SemanticLayerToolCallError(f"Error parsing metricflow output: {e}")

        return self.entities_cache[metrics_key]

    async def get_metrics_compiled_sql(
        self,
        metrics: List[str],
        group_by: Optional[List[GroupByParam]] = None,
        order_by: Optional[List[OrderByParam]] = None,
        where: Optional[str] = None,
        limit: Optional[int] = None,
    ):
        """
        Get compiled SQL for the given metrics and parameters using the local metricflow CLI.

        Args:
            metrics: List of metric names to get compiled SQL for
            group_by: List of group by parameters (dimensions/entities with optional grain)
            order_by: List of order by parameters
            where: Optional SQL WHERE clause to filter results
            limit: Optional limit for number of results

        Returns:
            GetMetricsCompiledSqlResult with either the compiled SQL or an error
        """
        from dbt_mcp.semantic_layer.types import GetMetricsCompiledSqlSuccess, GetMetricsCompiledSqlError
        
        try:
            with self.client.session():
                parsed_order_by = self._get_order_bys(
                    order_by=order_by, metrics=metrics, group_by=group_by
                )
                
                compiled_sql = self.client.compile_sql(
                    metrics=metrics,
                    group_by=[g.name for g in group_by] if group_by else None,
                    order_by=parsed_order_by,
                    where=[where] if where else None,
                    limit=limit,
                )

                return GetMetricsCompiledSqlSuccess(sql=compiled_sql)
        except Exception as e:
            return GetMetricsCompiledSqlError(error=str(e))

    async def query_metrics(
        self,
        metrics: List[str],
        group_by: Optional[List[GroupByParam]] = None,
        order_by: Optional[List[OrderByParam]] = None,
        where: Optional[str] = None,
        limit: Optional[int] = None,
    ):
        """
        Query metrics using the local metricflow CLI.

        Args:
            metrics: List of metric names to query
            group_by: List of group by parameters (dimensions/entities with optional grain)
            order_by: List of order by parameters
            where: Optional SQL WHERE clause to filter results
            limit: Optional limit for number of results

        Returns:
            QueryMetricsResult with either the query results or an error
        """
        from dbt_mcp.semantic_layer.types import QueryMetricsSuccess
        
        try:
            with self.client.session():
                parsed_order_by = self._get_order_bys(
                    order_by=order_by, metrics=metrics, group_by=group_by
                )
                
                query_result = self.client.query(
                    metrics=metrics,
                    group_by=group_by,
                    order_by=parsed_order_by,
                    where=[where] if where else None,
                    limit=limit,
                )
                
                json_result = DEFAULT_RESULT_FORMATTER(query_result)
                return QueryMetricsSuccess(result=json_result or "")
        except Exception as e:
            return QueryMetricsError(error=str(e))

    def _get_order_bys(
        self,
        order_by: Optional[List[OrderByParam]],
        metrics: List[str] = [],
        group_by: Optional[List[GroupByParam]] = None,
    ):
        """
        Convert OrderByParam objects to the format expected by the client.
        """
        result = []
        if order_by is None:
            return result
            
        queried_group_by = {g.name: g for g in group_by} if group_by else {}
        queried_metrics = set(metrics)
        
        for o in order_by:
            if o.name in queried_metrics:
                result.append(OrderByMetric(name=o.name, descending=o.descending))
            elif o.name in queried_group_by:
                selected_group_by = queried_group_by[o.name]
                result.append(
                    OrderByGroupBy(
                        name=selected_group_by.name,
                        descending=o.descending,
                        grain=selected_group_by.grain,
                    )
                )
            else:
                from dbt_mcp.errors import InvalidParameterError
                raise InvalidParameterError(
                    f"Order by `{o.name}` not found in metrics or group by"
                )
        return result