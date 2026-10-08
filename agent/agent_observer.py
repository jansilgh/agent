from typing import Protocol

from domain.agent_run_result import AgentRunStatus
from domain.model_response import ModelResponse
from domain.tool_call import ToolCall
from domain.tool_result import ToolResult


class AgentObserver(Protocol):

    def on_agent_started(self) -> None:
        ...

    def on_step_started(self, step: int) -> None:
        ...

    def on_tool_started(
            self,
            tool_call: ToolCall
    ) -> None:
        ...

    def on_tool_finished(
            self,
            tool_call: ToolCall,
            result: ToolResult
    ) -> None:
        ...

    def on_agent_finished(
            self,
            response: ModelResponse
    ) -> None:
        ...

    def on_agent_stopped(
            self,
            status: AgentRunStatus
    ) -> None:
        ...