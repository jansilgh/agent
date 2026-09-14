from dataclasses import dataclass

from domain.message import ToolCall


@dataclass
class ModelResponse:
    content: str | None
    tool_calls: list[ToolCall]
    finish_reason: str | None
