from __future__ import annotations

import logging
import os
from pathlib import Path

LOG_FILENAME = "dbt-mcp.log"


def _find_repo_root() -> Path:
    module_path = Path(__file__).resolve().parent
    home = Path.home().resolve()
    for candidate in [module_path, *module_path.parents]:
        if (
            (candidate / ".git").exists()
            or (candidate / "pyproject.toml").exists()
            or candidate == home
        ):
            return candidate
    return module_path


def configure_logging(file_logging: bool) -> None:
    # Always configure console logging for visibility
    root_logger = logging.getLogger()
    
    # Check if we should enable console logging (e.g., for debugging)
    enable_console_logging = os.environ.get("DBT_MCP_CONSOLE_LOGGING", "false").lower() in ("true", "1", "yes")
    
    # Set logging level from environment variable or default to INFO
    log_level = os.environ.get("DBT_MCP_LOG_LEVEL", "INFO")
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    root_logger.setLevel(numeric_level)
    
    formatter = logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
    
    # Add console handler if enabled
    if enable_console_logging:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(numeric_level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
    
    # Add file handler if file logging is enabled
    if file_logging:
        repo_root = _find_repo_root()
        log_path = repo_root / LOG_FILENAME

        # Check if file handler already exists
        for handler in root_logger.handlers:
            if (
                isinstance(handler, logging.FileHandler)
                and Path(handler.baseFilename) == log_path
            ):
                return

        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)