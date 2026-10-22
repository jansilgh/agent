import json

from agent.conversation import Conversation
from agent.tool_registry import ToolRegistry
from agent.context import ContextBuilder
from agent.agent_observer import AgentObserver
from agent.console_observer import ConsoleAgentObserver
from agent.structured_output import (
    StructuredOutputError,
    StructuredOutputValidator
)
from domain.message import ToolCall
from domain.model import Model
from domain.file import File
from domain.agent_run_result import (
    AgentRunResult,
    AgentRunStatus,
    AgentRunErrorCode
)
from domain.structured_output_config import StructuredOutputConfig
from domain.message import SystemMessage
from domain.model_error import ModelProviderError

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
            files: list[File] | None = None,
            output_config: StructuredOutputConfig | None = None,
    ) -> AgentRunResult:
        self.observer.on_agent_started()

        try:
            result = self._run_steps(
                conversation=conversation,
                text=text,
                files=files,
                output_config=output_config,
            )
        except Exception:
            self.observer.on_agent_stopped(
                status=AgentRunStatus.FAILED,
            )
            raise

        if result.status == AgentRunStatus.COMPLETED:
            self.observer.on_agent_finished()
        else:
            self.observer.on_agent_stopped(
                status=result.status,
            )

        return result

    def _run_steps(
            self,
            conversation: Conversation,
            text: str | None = None,
            files: list[File] | None = None,
            output_config: StructuredOutputConfig | None = None,
    ) -> AgentRunResult:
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

            if output_config is None:
                context = self.context_builder.build(
                    conversation
                )
            else:
                effective_instruction = (
                    self._build_effective_system_instruction(
                        conversation,
                        output_config,
                    )
                )

                context = self.context_builder.build(
                    conversation=conversation,
                    system_instruction=effective_instruction
                )

            try:
                response = self.model.chat(
                    messages=context,
                    tools=self.tool_registry.get_all(),
                )
            except ModelProviderError as exc:
                return AgentRunResult(
                    response=None,
                    step_count=step + 1,
                    status=AgentRunStatus.FAILED,
                    tool_calls=tool_calls,
                    tool_errors=tool_errors,
                    error=str(exc),
                    error_code=AgentRunErrorCode.MODEL_ERROR,
                )

            if response.output_truncated:
                return AgentRunResult(
                    response=response.content,
                    step_count=step + 1,
                    status=AgentRunStatus.FAILED,
                    tool_calls=tool_calls,
                    tool_errors=tool_errors,
                    error=(
                        'Model output was truncated '
                        f'(finish_reason={response.finish_reason}).'
                    ),
                    error_code=AgentRunErrorCode.OUTPUT_TRUNCATED,
                )

            if not response.tool_calls:
                conversation.add_assistant_message(
                    response.content
                )

                structured_output = None

                if output_config is not None:
                    try:
                        structured_output = StructuredOutputValidator.validate(
                            content=response.content or '',
                            schema=output_config.schema
                        )
                    except StructuredOutputError as exc:
                        return AgentRunResult(
                            response=response.content,
                            step_count=step + 1,
                            status=AgentRunStatus.FAILED,
                            tool_calls=tool_calls,
                            tool_errors=tool_errors,
                            error=str(exc),
                            error_code=(
                                AgentRunErrorCode.INVALID_STRUCTURED_OUTPUT
                            )
                        )

                return AgentRunResult(
                    response=response.content or '',
                    step_count=step + 1,
                    status=AgentRunStatus.COMPLETED,
                    tool_calls=tool_calls,
                    tool_errors=tool_errors,
                    structured_output=structured_output,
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

    def _build_effective_system_instruction(
            self,
            conversation: Conversation,
            output_config: StructuredOutputConfig,
    ) -> str:
        base_instructions = [
            message.content
            for message in conversation.get_messages()
            if isinstance(message, SystemMessage)
        ]

        schema_json = json.dumps(
            output_config.schema,
            ensure_ascii=False,
            indent=2,
        )

        structured_instruction = (
            f'{output_config.description}\n'
            'When providing your final answer, return only plain, valid JSON.'
            'Do not use Markdown code fences nor anything else.\n'
            'The returned JSON must conform to this schema:\n'
            '```json\n'
            f'{schema_json}\n'
            f'```'
        )

        instructions = [
            instruction
            for instruction in base_instructions
            if instruction.strip()
        ]

        instructions.append(structured_instruction)

        return "\n\n".join(instructions)