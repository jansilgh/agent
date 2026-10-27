from dataclasses import dataclass


@dataclass
class ToolResult:
    successful: bool
    content: str
    error: str | None = None
