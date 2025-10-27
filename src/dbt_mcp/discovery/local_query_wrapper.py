#!/usr/bin/env python3
"""
Local Query API Wrapper for dbt metadata and MetricFlow integration.

This module provides local-only access to model, column, and metric information
using dbt manifests and MetricFlow CLI, replacing cloud-based discovery tools.
"""

import json
import os
import yaml
import subprocess
from typing import Dict, List, Any, Optional


class MetadataExtractorOnDemand:
    """Local metadata extractor using dbt manifests and MetricFlow."""

    def __init__(self, project_dir: str = None, target_dir: str = "target"):
        """
        Initialize the metadata extractor.

        Args:
            project_dir: Path to the dbt project directory (defaults to DBT_PROJECT_DIR env var)
            target_dir: Path to the target directory with manifest files
        """
        # Use DBT_PROJECT_DIR environment variable as default
        if project_dir is None:
            project_dir = os.environ.get("DBT_PROJECT_DIR", ".")

        self.project_dir = project_dir
        self.target_dir = os.path.join(project_dir, target_dir)
        self.manifest_path = os.path.join(self.target_dir, "manifest.json")
        self.semantic_manifest_path = os.path.join(self.target_dir, "semantic_manifest.json")

    def _ensure_manifests_exist(self):
        """Ensure manifest files exist by running dbt parse if needed."""
        if not os.path.exists(self.manifest_path) or not os.path.exists(self.semantic_manifest_path):
            print("Manifest files not found. Running 'dbt parse' to generate them...")
            try:
                result = subprocess.run(
                    ["dbt", "parse"],
                    cwd=self.project_dir,
                    capture_output=True,
                    text=True,
                    check=True
                )
                print("Successfully generated manifest files.")
            except subprocess.CalledProcessError as e:
                raise RuntimeError(f"Failed to generate manifest files: {e.stderr}")

    def query_model_info(self, model_name: str) -> Dict[str, Any]:
        """Query information about a specific model."""
        self._ensure_manifests_exist()

        try:
            with open(self.manifest_path, 'r') as f:
                manifest = json.load(f)

            # Find the model in the manifest
            model_info = None
            for node_id, node in manifest.get('nodes', {}).items():
                if node.get('name') == model_name and node.get('resource_type') == 'model':
                    model_info = {
                        'name': node.get('name'),
                        'unique_id': node.get('unique_id'),
                        'description': node.get('description', ''),
                        'database': node.get('database', ''),
                        'schema': node.get('schema', ''),
                        'alias': node.get('alias', ''),
                        'compiled_code': node.get('compiled_code', ''),
                        'raw_code': node.get('raw_code', ''),
                        'columns': node.get('columns', {}),
                        'config': node.get('config', {}),
                        'tags': node.get('tags', []),
                        'meta': node.get('meta', {}),
                    }
                    break

            return model_info or {}

        except Exception as e:
            return {"error": f"Failed to query model info: {str(e)}"}

    def query_column_info(self, model_name: str, column_name: str) -> Dict[str, Any]:
        """Query information about a specific column in a model."""
        model_info = self.query_model_info(model_name)

        if "error" in model_info:
            return model_info

        columns = model_info.get('columns', {})
        column_info = columns.get(column_name)

        if column_info:
            return {
                'model_name': model_name,
                'column_name': column_name,
                'description': column_info.get('description', ''),
                'data_type': column_info.get('data_type', ''),
                'meta': column_info.get('meta', {}),
                'tags': column_info.get('tags', []),
            }
        else:
            return {"error": f"Column '{column_name}' not found in model '{model_name}'"}

    def query_metric_info(self, metric_name: str) -> Dict[str, Any]:
        """Query information about a specific metric."""
        self._ensure_manifests_exist()

        try:
            with open(self.semantic_manifest_path, 'r') as f:
                semantic_manifest = json.load(f)

            # Find the metric in the semantic manifest (metrics is a list, not a dict)
            metric_info = None
            metrics_list = semantic_manifest.get('metrics', [])

            for metric in metrics_list:
                if metric.get('name') == metric_name:
                    metric_info = {
                        'name': metric.get('name'),
                        'description': metric.get('description', ''),
                        'label': metric.get('label', ''),
                        'type': metric.get('type', ''),
                        'type_params': metric.get('type_params', {}),
                        'filter': metric.get('filter', {}),
                        'metadata': metric.get('metadata', {}),
                        'time_granularity': metric.get('time_granularity'),
                        'config': metric.get('config', {}),
                    }
                    break

            return metric_info or {"error": f"Metric '{metric_name}' not found"}

        except Exception as e:
            return {"error": f"Failed to query metric info: {str(e)}"}

    def query_metric_dimensions(self, metric_name: str) -> Dict[str, Any]:
        """Query dimensions available for a metric using mf CLI."""
        try:
            result = subprocess.run(
                ["mf", "list", "dimensions", "--metrics", metric_name],
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                check=True
            )

            # Parse the human-readable output
            dimensions = []
            lines = result.stdout.strip().split('\n')

            for line in lines:
                line = line.strip()
                if line.startswith('•'):
                    dimension_name = line[1:].strip()
                    dimensions.append({
                        'name': dimension_name,
                        'metric': metric_name
                    })

            return {
                'metric_name': metric_name,
                'dimensions': dimensions
            }

        except subprocess.CalledProcessError as e:
            return {"error": f"Failed to query metric dimensions: {e.stderr}"}
        except Exception as e:
            return {"error": f"Failed to query metric dimensions: {str(e)}"}

    def query_metric_entities(self, metric_name: str) -> Dict[str, Any]:
        """Query entities available for a metric using mf CLI."""
        try:
            result = subprocess.run(
                ["mf", "list", "entities", "--metrics", metric_name],
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                check=True
            )

            # Parse the human-readable output
            entities = []
            lines = result.stdout.strip().split('\n')

            for line in lines:
                line = line.strip()
                if line.startswith('•'):
                    entity_name = line[1:].strip()
                    entities.append({
                        'name': entity_name,
                        'metric': metric_name
                    })

            return {
                'metric_name': metric_name,
                'entities': entities
            }

        except subprocess.CalledProcessError as e:
            return {"error": f"Failed to query metric entities: {e.stderr}"}
        except Exception as e:
            return {"error": f"Failed to query metric entities: {str(e)}"}

    def get_available_metrics(self) -> Dict[str, Any]:
        """Get list of available metrics using mf CLI."""
        try:
            result = subprocess.run(
                ["mf", "list", "metrics"],
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                check=True
            )

            # Parse the human-readable output
            metrics = []
            lines = result.stdout.strip().split('\n')

            for line in lines:
                line = line.strip()
                if line.startswith('•'):
                    if ':' in line:
                        metric_name = line[1:].split(':')[0].strip()
                        dimensions_part = line.split(':', 1)[1].strip() if ':' in line else ""
                        metrics.append({
                            'name': metric_name,
                            'available_dimensions': dimensions_part
                        })

            return {
                'metrics': metrics,
                'total_count': len(metrics)
            }

        except subprocess.CalledProcessError as e:
            return {"error": f"Failed to get available metrics: {e.stderr}"}
        except Exception as e:
            return {"error": f"Failed to get available metrics: {str(e)}"}

    def execute_metric_query(self,
                           metric_name: str,
                           group_by: List[str] = None,
                           order: List[str] = None,
                           start_time: str = None,
                           end_time: str = None,
                           limit: int = None,
                           explain: bool = False) -> Dict[str, Any]:
        """Execute a MetricFlow query using mf CLI."""
        try:
            command = ["mf", "query", "--metrics", metric_name]

            if explain:
                command.append("--explain")
            else:
                command.append("--csv")

            if group_by:
                command.extend(["--group-by", ",".join(group_by)])

            if order:
                command.extend(["--order", ",".join(order)])

            if start_time:
                command.extend(["--start-time", start_time])

            if end_time:
                command.extend(["--end-time", end_time])

            if limit:
                command.extend(["--limit", str(limit)])

            result = subprocess.run(
                command,
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                check=True
            )

            if explain:
                # For explain, extract SQL from the output
                lines = result.stdout.strip().split('\n')
                sql_lines = []
                sql_started = False

                for line in lines:
                    if "🔎 SQL" in line or "SQL:" in line:
                        sql_started = True
                        continue

                    if sql_started:
                        if line.strip() and not line.startswith('🟢') and not line.startswith('✔'):
                            sql_lines.append(line)

                return {
                    'query_type': 'explain',
                    'metric_name': metric_name,
                    'sql': '\n'.join(sql_lines).strip()
                }
            else:
                # For data query, return CSV results
                return {
                    'query_type': 'data',
                    'metric_name': metric_name,
                    'csv_data': result.stdout
                }

        except subprocess.CalledProcessError as e:
            return {"error": f"Failed to execute metric query: {e.stderr}"}
        except Exception as e:
            return {"error": f"Failed to execute metric query: {str(e)}"}


class QueryAPIWrapper:
    """Simplified API wrapper for local metadata queries."""

    def __init__(self, project_dir: str = None):
        """
        Initialize the API wrapper.

        Args:
            project_dir: Path to the dbt project directory (defaults to DBT_PROJECT_DIR env var)
        """
        self.extractor = MetadataExtractorOnDemand(project_dir)

    def get_model_info(self, model_name: str) -> str:
        """Get information about a model in JSON format."""
        info = self.extractor.query_model_info(model_name)
        return json.dumps(info, indent=2, ensure_ascii=False)

    def get_column_info(self, model_name: str, column_name: str) -> str:
        """Get information about a column in JSON format."""
        info = self.extractor.query_column_info(model_name, column_name)
        return json.dumps(info, indent=2, ensure_ascii=False)

    def get_metric_info(self, metric_name: str) -> str:
        """Get information about a metric in JSON format."""
        info = self.extractor.query_metric_info(metric_name)
        return json.dumps(info, indent=2, ensure_ascii=False)

    def get_metric_dimensions(self, metric_name: str) -> str:
        """Get dimensions available for a metric in JSON format."""
        info = self.extractor.query_metric_dimensions(metric_name)
        return json.dumps(info, indent=2, ensure_ascii=False)

    def get_metric_entities(self, metric_name: str) -> str:
        """Get entities available for a metric in JSON format."""
        info = self.extractor.query_metric_entities(metric_name)
        return json.dumps(info, indent=2, ensure_ascii=False)

    def get_available_metrics(self) -> str:
        """Get list of available metrics in JSON format."""
        info = self.extractor.get_available_metrics()
        return json.dumps(info, indent=2, ensure_ascii=False)

    def execute_query(self,
                     metric_name: str,
                     group_by: List[str] = None,
                     order: List[str] = None,
                     start_time: str = None,
                     end_time: str = None,
                     limit: int = None,
                     explain: bool = False) -> str:
        """Execute a MetricFlow query and return results in JSON format."""
        info = self.extractor.execute_metric_query(
            metric_name=metric_name,
            group_by=group_by,
            order=order,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
            explain=explain
        )
        return json.dumps(info, indent=2, ensure_ascii=False)