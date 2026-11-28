from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from agent_core.domain.attachment import AttachmentWarning
from agent_core.domain.usage import StepUsage, Usage


class AgentRunStatus(Enum):
    COMPLETED = "completed"
    MAX_STEPS_REACHED = "max_steps_reached"
    FAILED = "failed"


class AgentRunErrorCode(Enum):
    MODEL_ERROR = "model_error"
    INVALID_STRUCTURED_OUTPUT = "invalid_structured_output"
    OUTPUT_TRUNCATED = "output_truncated"
    CONTEXT_ERROR = "context_error"


@dataclass
class AgentRunResult:
    response: str | None
    step_count: int
    status: AgentRunStatus
    tool_calls: list[str] = field(default_factory=list)
    tool_errors: list[str] = field(default_factory=list)
    structured_output: Any | None = None
    error: str | None = None
    error_code: AgentRunErrorCode | None = None
    usage: Usage = field(default_factory=Usage)
    steps_usage: list[StepUsage] = field(default_factory=list)
    context_usage: Usage = field(default_factory=Usage)
    repair_attempts: int = 0
    repair_errors: list[str] = field(default_factory=list)
    attachment_warnings: list[AttachmentWarning] = field(default_factory=list)
