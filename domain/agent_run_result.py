from dataclasses import dataclass, field

@dataclass
class AgentRunResult:
    response: str
    step_count: int
    tool_calls: list[str] = field(default_factory=list)
    tool_errors: list[str] = field(default_factory=list)