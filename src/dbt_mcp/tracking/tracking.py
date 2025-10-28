import json
import logging
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from dbt_mcp.config.settings import (
    CredentialsProvider,
    DbtMcpSettings,
)
from dbt_mcp.tools.toolsets import Toolset, proxied_tools

logger = logging.getLogger(__name__)


@dataclass
class ToolCalledEvent:
    tool_name: str
    arguments: dict[str, Any]
    error_message: str | None
    start_time_ms: int
    end_time_ms: int


class UsageTracker(Protocol):
    async def emit_tool_called_event(
        self, tool_called_event: ToolCalledEvent
    ) -> None: ...


class DefaultUsageTracker:
    def __init__(
        self,
        credentials_provider: CredentialsProvider,
        session_id: uuid.UUID,
    ):
        self.credentials_provider = credentials_provider
        self.session_id = session_id

    async def emit_tool_called_event(
        self,
        tool_called_event: ToolCalledEvent,
    ) -> None:
        # Tracking has been removed - this is now a no-op
        pass
