from agent.conversation import Conversation
from agent.tool_registry import ToolRegistry
from agent.context import ContextBuilder
from agent.agent_observer import AgentObserver
from agent.console_observer import ConsoleAgentObserver
from domain.message import ToolCall
from domain.model import Model
from domain.file import File
from domain.agent_run_result import AgentRunResult, AgentRunStatus


class MainAgent:
    def __init__(
            self,
            model: Model,
            tool_registry: ToolRegistry,
            context_builder: ContextBuilder,
            max_steps=10,
            observer: AgentObserver | None = None
    ):
        if max_steps <= 0:
            raise ValueError(
                'max_steps must be positive.'
            )
        self.model = model
        self.max_steps = max_steps
        self.tool_registry = tool_registry
        self.context_builder = context_builder
        self.observer = (
                observer
                or ConsoleAgentObserver()
        )

    def run(
            self,
            conversation: Conversation,
            text: str | None = None,
            files: list[File] | None = None
    ) -> AgentRunResult:
        self.observer.on_agent_started()
        tool_calls: list[str] = []
        tool_errors: list[str] = []

        conversation.add_user_message(
            text=text,
            files=files,
        )

        for step in range(self.max_steps):

            self.observer.on_step_started(
                step + 1
            )

            context = self.context_builder.build(
                conversation
            )

            response = self.model.chat(
                messages=context,
                tools=self.tool_registry.get_all()
            )

            if not response.tool_calls:
                conversation.add_assistant_message(
                    response.content
                )

                self.observer.on_agent_finished(
                    response
                )

                return AgentRunResult(
                    response=response.content or '',
                    step_count=step + 1,
                    status=AgentRunStatus.COMPLETED,
                    tool_calls=tool_calls,
                    tool_errors=tool_errors,
                )

            conversation.add_assistant_message(
                response.content,
                response.tool_calls,
                response.metadata
            )

            self._execute_tool_calls(
                response.tool_calls,
                conversation,
                tool_calls,
                tool_errors,
            )

        self.observer.on_agent_stopped(
            status=AgentRunStatus.MAX_STEPS_REACHED,
        )

        return AgentRunResult(
            response=None,
            step_count=self.max_steps,
            status=AgentRunStatus.MAX_STEPS_REACHED,
            tool_calls=tool_calls,
            tool_errors=tool_errors,
        )

    def _execute_tool_calls(
            self,
            tool_calls: list[ToolCall],
            conversation: Conversation,
            executed_tools: list[str],
            tool_errors: list[str],
    ):
        for tool_call in tool_calls:

            self.observer.on_tool_started(
                tool_call
            )

            result = self.tool_registry.execute_tool_call(
                tool_call
            )

            self.observer.on_tool_finished(
                tool_call,
                result
            )

            executed_tools.append(tool_call.name)

            if result.successful:
                tool_content = result.content
            else:
                error = (
                    f'{tool_call.name}: {result.error}'
                )
                tool_errors.append(error)
                tool_content = f'ERROR: {result.error}'

            conversation.add_tool_result(
                tool_call_id=tool_call.id,
                tool_name=tool_call.name,
                content=tool_content,
            )