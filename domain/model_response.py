from dataclasses import dataclass

from domain.tool_call import ToolCall


@dataclass
class ModelResponse:
    content: str | None
    tool_calls: list[ToolCall]
    finish_reason: str | None
    metadata: dict | None = None
