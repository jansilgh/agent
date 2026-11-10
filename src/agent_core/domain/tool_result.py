from dataclasses import dataclass
from enum import StrEnum


class ToolErrorCode(StrEnum):
    VALIDATION_ERROR = "validation_error"
    EXECUTION_ERROR = "execution_error"
    TIMEOUT = "timeout"
    DENIED = "denied"


@dataclass
class ToolResult:
    successful: bool
    content: str
    error: str | None = None
    error_code: ToolErrorCode | None = None
