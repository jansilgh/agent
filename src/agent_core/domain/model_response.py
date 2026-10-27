from dataclasses import dataclass

from agent_core.domain.tool_call import ToolCall


@dataclass
class ModelResponse:
    content: str | None
    tool_calls: list[ToolCall]
    finish_reason: str | None
    metadata: dict | None = None

    @property
    def output_truncated(self) -> bool:
        if self.finish_reason is None:
            return False

        return self.finish_reason.lower() in {
            'length',
            'max_tokens',
        }

    def __post_init__(self):
        if (
                self.content is None
                and not self.tool_calls
                and not self.output_truncated
        ):
            raise ValueError(
                'ModelResponse must contain text content or tool calls.'
            )
