import copy
import json
from dataclasses import dataclass, field, replace
from time import perf_counter
from typing import Any

from agent_core.agent.agent_observer import AgentObserver
from agent_core.agent.approval_handlers import DenyAllHandler
from agent_core.agent.attachment_normalizer import AttachmentNormalizer
from agent_core.agent.context_strategy import ContextStrategy
from agent_core.agent.conversation import Conversation
from agent_core.agent.null_observer import NullObserver
from agent_core.agent.structured_output import (
    StructuredOutputError,
    StructuredOutputValidator,
)
from agent_core.agent.tool_registry import ToolRegistry
from agent_core.domain.agent_run_result import (
    AgentRunErrorCode,
    AgentRunResult,
    AgentRunStatus,
)
from agent_core.domain.approval import (
    ApprovalDecision,
    ApprovalHandler,
    ApprovalRequest,
)
from agent_core.domain.attachment import AttachmentWarning
from agent_core.domain.context_error import ContextBudgetError
from agent_core.domain.file import File
from agent_core.domain.file_handling import FileHandlerConfig
from agent_core.domain.message import (
    AssistantMessage,
    Message,
    SystemMessage,
    ToolCall,
    UserMessage,
)
from agent_core.domain.model import Model
from agent_core.domain.model_error import (
    ModelError,
    ModelProviderError,
)
from agent_core.domain.structured_output_config import StructuredOutputConfig
from agent_core.domain.tool import Tool
from agent_core.domain.tool_result import ToolErrorCode, ToolResult
from agent_core.domain.usage import StepUsage, Usage

_MAX_REPAIR_ERROR_CHARS = 1000


@dataclass
class _RepairState:
    """Repair bookkeeping for one run, reported on AgentRunResult."""

    attempts: int = 0
    errors: list[str] = field(default_factory=list)


class MainAgent:
    def __init__(
        self,
        model: Model,
        tool_registry: ToolRegistry,
        context_strategy: ContextStrategy,
        max_steps: int = 10,
        observer: AgentObserver | None = None,
        approval_handler: ApprovalHandler | None = None,
        file_handler_config: FileHandlerConfig | None = None,
    ):
        if max_steps <= 0:
            raise ValueError("max_steps must be positive.")

        self.model = model
        self.max_steps = max_steps
        self.tool_registry = tool_registry
        self.context_strategy = context_strategy
        self.observer = observer if observer is not None else NullObserver()
        self.approval_handler = (
            approval_handler if approval_handler is not None else DenyAllHandler()
        )
        self.normalizer = AttachmentNormalizer(file_handler_config)

    def run(
        self,
        conversation: Conversation,
        text: str,
        files: list[File] | None = None,
        output_config: StructuredOutputConfig | None = None,
    ) -> AgentRunResult:
        original_message_count = len(conversation.messages)
        original_summary = conversation.summary
        repair = _RepairState()
        attachment_warnings: list[AttachmentWarning] = []

        self.observer.on_agent_started()

        try:
            result = self._run_steps(
                conversation=conversation,
                text=text,
                files=files,
                output_config=output_config,
                repair=repair,
                attachment_warnings=attachment_warnings,
            )
        except Exception:
            del conversation.messages[original_message_count:]
            conversation.summary = original_summary
            self.observer.on_agent_stopped(AgentRunStatus.FAILED)
            raise

        result = replace(
            result,
            repair_attempts=repair.attempts,
            repair_errors=list(repair.errors),
            attachment_warnings=attachment_warnings,
        )

        if result.status == AgentRunStatus.COMPLETED:
            self.observer.on_agent_finished()
        else:
            del conversation.messages[original_message_count:]
            conversation.summary = original_summary
            self.observer.on_agent_stopped(result.status)

        return result

    def _run_steps(
        self,
        conversation: Conversation,
        text: str | None = None,
        files: list[File] | None = None,
        output_config: StructuredOutputConfig | None = None,
        *,
        repair: _RepairState,
        attachment_warnings: list[AttachmentWarning],
    ) -> AgentRunResult:
        tool_calls: list[str] = []
        tool_errors: list[str] = []
        steps_usage: list[StepUsage] = []
        context_usages: list[Usage] = []
        repair_tail: list[Message] = []

        attachments = self.normalizer.normalize(files or [])

        attachment_warnings.extend(
            warning for attachment in attachments for warning in attachment.warnings
        )

        conversation.add_user_message(
            text=text,
            attachments=attachments,
        )

        for step in range(self.max_steps):
            self.observer.on_step_started(step + 1)

            instruction = (
                self._build_effective_system_instruction(conversation, output_config)
                if output_config is not None
                else None
            )

            try:
                built = self.context_strategy.build(
                    conversation=conversation,
                    system_instruction=instruction,
                )
            except (ModelError, ContextBudgetError) as exc:
                return self._build_result(
                    response=None,
                    step_count=step + 1,
                    status=AgentRunStatus.FAILED,
                    tool_calls=tool_calls,
                    tool_errors=tool_errors,
                    error=str(exc),
                    error_code=AgentRunErrorCode.CONTEXT_ERROR,
                    steps_usage=steps_usage,
                    context_usages=context_usages,
                )

            if built.usage is not None:
                context_usages.append(built.usage)

            if built.summary is not None:
                conversation.summary = built.summary

            context = [*built.messages, *repair_tail]

            started_at = perf_counter()

            try:
                response = self.model.chat(
                    messages=context,
                    tools=self.tool_registry.get_all(),
                    output_config=output_config,
                )
            except ModelProviderError as exc:
                elapsed = perf_counter() - started_at

                steps_usage.append(
                    StepUsage(step=step + 1, usage=Usage(latency_seconds=elapsed))
                )

                return self._build_result(
                    response=None,
                    step_count=step + 1,
                    status=AgentRunStatus.FAILED,
                    tool_calls=tool_calls,
                    tool_errors=tool_errors,
                    error=str(exc),
                    error_code=AgentRunErrorCode.MODEL_ERROR,
                    steps_usage=steps_usage,
                    context_usages=context_usages,
                )

            elapsed = perf_counter() - started_at

            provider_usage = response.usage or Usage()

            steps_usage.append(
                StepUsage(
                    step=step + 1,
                    usage=replace(provider_usage, latency_seconds=elapsed),
                )
            )

            if response.output_truncated:
                return self._build_result(
                    response=response.content,
                    step_count=step + 1,
                    status=AgentRunStatus.FAILED,
                    tool_calls=tool_calls,
                    tool_errors=tool_errors,
                    error=(
                        "Model output was truncated "
                        f"(finish_reason={response.finish_reason})."
                    ),
                    error_code=AgentRunErrorCode.OUTPUT_TRUNCATED,
                    steps_usage=steps_usage,
                    context_usages=context_usages,
                )

            if not response.tool_calls:
                structured_output = None

                if output_config is not None:
                    try:
                        structured_output = StructuredOutputValidator.validate(
                            content=response.content or "",
                            schema=output_config.schema,
                        )
                    except StructuredOutputError as exc:
                        error = str(exc)

                        if repair.attempts < output_config.max_repair_attempts:
                            repair.attempts += 1
                            repair.errors.append(error)
                            self.observer.on_repair_attempt(repair.attempts, error)

                            repair_tail.append(
                                AssistantMessage(
                                    content=response.content or "(empty response)",
                                    tool_calls=[],
                                )
                            )
                            repair_tail.append(
                                UserMessage(text=self._build_repair_prompt(error))
                            )
                            continue

                        return self._build_result(
                            response=response.content,
                            step_count=step + 1,
                            status=AgentRunStatus.FAILED,
                            tool_calls=tool_calls,
                            tool_errors=tool_errors,
                            error=error,
                            error_code=AgentRunErrorCode.INVALID_STRUCTURED_OUTPUT,
                            steps_usage=steps_usage,
                            context_usages=context_usages,
                        )

                conversation.add_assistant_message(response.content)

                return self._build_result(
                    response=response.content or "",
                    step_count=step + 1,
                    status=AgentRunStatus.COMPLETED,
                    tool_calls=tool_calls,
                    tool_errors=tool_errors,
                    structured_output=structured_output,
                    steps_usage=steps_usage,
                    context_usages=context_usages,
                )

            conversation.add_assistant_message(
                response.content, response.tool_calls, response.metadata
            )

            repair_tail.clear()

            self._execute_tool_calls(
                response.tool_calls,
                conversation,
                tool_calls,
                tool_errors,
            )

        return self._build_result(
            response=None,
            step_count=self.max_steps,
            status=AgentRunStatus.MAX_STEPS_REACHED,
            tool_calls=tool_calls,
            tool_errors=tool_errors,
            steps_usage=steps_usage,
            context_usages=context_usages,
        )

    def _build_result(
        self,
        *,
        response: str | None,
        step_count: int,
        status: AgentRunStatus,
        steps_usage: list[StepUsage],
        context_usages: list[Usage],
        tool_calls: list[str] | None = None,
        tool_errors: list[str] | None = None,
        structured_output: Any | None = None,
        error: str | None = None,
        error_code: AgentRunErrorCode | None = None,
    ) -> AgentRunResult:
        return AgentRunResult(
            response=response,
            step_count=step_count,
            status=status,
            tool_calls=tool_calls or [],
            tool_errors=tool_errors or [],
            structured_output=structured_output,
            error=error,
            error_code=error_code,
            usage=Usage.aggregate(
                [*(item.usage for item in steps_usage), *context_usages]
            ),
            steps_usage=steps_usage,
            context_usage=Usage.aggregate(context_usages),
        )

    def _execute_tool_calls(
        self,
        tool_calls: list[ToolCall],
        conversation: Conversation,
        executed_tools: list[str],
        tool_errors: list[str],
    ) -> None:
        for tool_call in tool_calls:
            self.observer.on_tool_started(tool_call)

            result = self._run_tool_call(tool_call)

            self.observer.on_tool_finished(tool_call, result)

            executed_tools.append(tool_call.name)

            if result.successful:
                tool_content = result.content
            else:
                error = f"{tool_call.name}: {result.error}"
                tool_errors.append(error)
                tool_content = f"ERROR: {result.error}"

            conversation.add_tool_result(
                tool_call_id=tool_call.id,
                tool_name=tool_call.name,
                content=tool_content,
            )

    def _run_tool_call(self, tool_call: ToolCall) -> ToolResult:
        tool = self.tool_registry.get(tool_call.name)

        if tool is not None and tool.requires_approval:
            invalid = self.tool_registry.validate_tool_call(tool_call)

            if invalid is not None:
                return invalid

            denied = self._request_approval(tool_call, tool)

            if denied is not None:
                return denied

        return self.tool_registry.execute_tool_call(tool_call)

    def _request_approval(
        self,
        tool_call: ToolCall,
        tool: Tool,
    ) -> ToolResult | None:
        """Return None when approved, or a failed ToolResult when denied."""
        request = ApprovalRequest(
            tool_call_id=tool_call.id,
            tool_name=tool_call.name,
            arguments=copy.deepcopy(tool_call.arguments),
            description=tool.description,
        )

        decision = self.approval_handler.request_approval(request)

        if not isinstance(decision, ApprovalDecision):
            raise TypeError("ApprovalHandler must return an ApprovalDecision.")

        if decision.approved:
            return None

        error = (
            f"Tool call '{tool_call.name}' was denied: "
            f"{decision.reason or 'no reason given'}"
        )

        return ToolResult(
            successful=False,
            content=error,
            error=error,
            error_code=ToolErrorCode.DENIED,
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
            f"{output_config.description}\n"
            "When providing your final answer, return only plain, valid JSON. "
            "Do not use Markdown code fences nor anything else.\n"
            "The returned JSON must conform to this schema:\n"
            "```json\n"
            f"{schema_json}\n"
            f"```"
        )

        instructions = [
            instruction for instruction in base_instructions if instruction.strip()
        ]

        instructions.append(structured_instruction)

        return "\n\n".join(instructions)

    @staticmethod
    def _build_repair_prompt(error: str) -> str:
        if len(error) > _MAX_REPAIR_ERROR_CHARS:
            error = error[:_MAX_REPAIR_ERROR_CHARS] + " ...[truncated]"

        return (
            "Your previous response was rejected because it does not satisfy the "
            "required output format.\n"
            f"Error: {error}\n"
            "Reply again with only the corrected JSON: no explanations and no "
            "Markdown code fences. It must conform to the schema given in the "
            "instructions."
        )
