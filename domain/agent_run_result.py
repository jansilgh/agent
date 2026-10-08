from dataclasses import dataclass, field
from enum import Enum

class AgentRunStatus(Enum):
    COMPLETED = 'completed'
    MAX_STEPS_REACHED = 'max_steps_reached'
    FAILED = 'failed'

@dataclass
class AgentRunResult:
    response: str | None
    step_count: int
    status: AgentRunStatus
    tool_calls: list[str] = field(default_factory=list)
    tool_errors: list[str] = field(default_factory=list)