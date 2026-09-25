from dataclasses import dataclass

from domain.tool_call import ToolCall


@dataclass
class ModelResponse:
    content: str | None
    tool_calls: list[ToolCall]
    finish_reason: str | None
    metadata: dict | None = None

    def __post_init__(self):
        if self.content is None and not self.tool_calls:
            raise ValueError(
                'ModelResponse must contain text content or tool calls.'
            )
