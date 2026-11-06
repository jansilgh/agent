import logging

from agent_core.domain.agent_run_result import AgentRunStatus
from agent_core.domain.tool_call import ToolCall
from agent_core.domain.tool_result import ToolResult

logger = logging.getLogger(__name__)


class LoggingObserver:
    """Observer that reports agent lifecycle events through logging."""

    def on_agent_started(self) -> None:
        logger.info("Agent run started.")

    def on_step_started(self, step: int) -> None:
        logger.debug("Agent step %d started.", step)

    def on_tool_started(self, tool_call: ToolCall) -> None:
        logger.info("Tool started: %s", tool_call.name)

    def on_tool_finished(
        self,
        tool_call: ToolCall,
        result: ToolResult,
    ) -> None:
        if result.successful:
            logger.info("Tool finished: %s", tool_call.name)
        else:
            logger.warning(
                "Tool failed: %s; error: %s",
                tool_call.name,
                result.error,
            )

    def on_agent_finished(self) -> None:
        logger.info("Agent run completed.")

    def on_agent_stopped(self, status: AgentRunStatus) -> None:
        logger.warning("Agent run stopped with status: %s", status.value)

    def on_repair_attempt(self, attempt: int, error: str) -> None:
        logger.warning("Structured output repair attempt %d: %s", attempt, error)
