from agent_core.domain.agent_run_result import AgentRunStatus
from agent_core.domain.tool_call import ToolCall
from agent_core.domain.tool_result import ToolResult


class NullObserver:
    """Observer that intentionally ignores all agent lifecycle events."""

    def on_agent_started(self) -> None:
        pass

    def on_step_started(self, step: int) -> None:
        pass

    def on_tool_started(self, tool_call: ToolCall) -> None:
        pass

    def on_tool_finished(
        self,
        tool_call: ToolCall,
        result: ToolResult,
    ) -> None:
        pass

    def on_agent_finished(self) -> None:
        pass

    def on_agent_stopped(self, status: AgentRunStatus) -> None:
        pass

    def on_repair_attempt(self, attempt: int, error: str) -> None:
        pass
