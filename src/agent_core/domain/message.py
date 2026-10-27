from dataclasses import dataclass
from typing import Any

from agent_core.domain.file import File
from agent_core.domain.tool_call import ToolCall


@dataclass
class SystemMessage:
    content: str

@dataclass
class UserMessage:
    text: str | None
    files: list[File] | None = None

@dataclass
class AssistantMessage:
    content: str | None
    tool_calls: list[ToolCall]
    metadata: dict[str, Any] | None = None

@dataclass
class ToolMessage:
    tool_call_id: str
    tool_name: str
    content: str

Message = (
        SystemMessage
        | UserMessage
        | AssistantMessage
        | ToolMessage
    )
