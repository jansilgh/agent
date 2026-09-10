from dataclasses import dataclass

@dataclass
class ModelResponse:
    content: str | None
    tool_calls: list
    finish_reason: str | None
