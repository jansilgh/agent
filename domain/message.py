from dataclasses import dataclass

from domain.file import File

@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict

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

@dataclass
class ToolMessage:
    tool_call_id: str
    content: str

Message = (
        SystemMessage
        | UserMessage
        | AssistantMessage
        | ToolMessage
    )
