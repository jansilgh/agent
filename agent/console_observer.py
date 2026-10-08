from domain.agent_run_result import AgentRunStatus
from domain.model_response import ModelResponse
from domain.tool_call import ToolCall
from domain.tool_result import ToolResult


class ConsoleAgentObserver:

    def on_agent_started(self) -> None:
        print('Agent started.')

    def on_step_started(
            self,
            step: int
    ) -> None:
        print(
            f"{'=' * 10} Agent step {step} {'=' * 10}"
        )

    def on_tool_started(
            self,
            tool_call: ToolCall
    ) -> None:
        print(
            f'Tool: {tool_call.name}'
        )
        print(
            f'Arguments: {tool_call.arguments}'
        )

    def on_tool_finished(
            self,
            tool_call: ToolCall,
            result: ToolResult
    ) -> None:
        if result.successful:
            print(
                f'Result: {result.content}'
            )
        else:
            print(
                f'Error: {result.error}'
            )

    def on_agent_finished(
            self,
            response: ModelResponse
    ) -> None:
        print('Agent finished.')

    def on_agent_stopped(
            self,
            status: AgentRunStatus
    ) -> None:
        print(f'Agent stopped: {status.value}.')