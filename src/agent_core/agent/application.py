from agent_core.agent.agent_observer import AgentObserver
from agent_core.agent.context_strategy import ContextStrategy
from agent_core.agent.conversation import Conversation
from agent_core.agent.conversation_store import ConversationStore
from agent_core.agent.main_agent import MainAgent
from agent_core.agent.tool_registry import ToolRegistry
from agent_core.domain.agent_run_result import AgentRunResult, AgentRunStatus
from agent_core.domain.approval import ApprovalHandler
from agent_core.domain.file import File
from agent_core.domain.file_handling import FileHandlerConfig
from agent_core.domain.model import Model
from agent_core.domain.structured_output_config import StructuredOutputConfig


class AgentApplication:
    """Public application interface for running an agent."""

    def __init__(
        self,
        model: Model,
        tool_registry: ToolRegistry,
        context_strategy: ContextStrategy,
        max_steps: int = 10,
        observer: AgentObserver | None = None,
        system_prompt: str | None = None,
        approval_handler: ApprovalHandler | None = None,
        file_handler_config: FileHandlerConfig | None = None,
    ):
        self.agent = MainAgent(
            model=model,
            tool_registry=tool_registry,
            context_strategy=context_strategy,
            max_steps=max_steps,
            observer=observer,
            approval_handler=approval_handler,
            file_handler_config=file_handler_config,
        )
        self.system_prompt = system_prompt

    def run(
        self,
        text: str,
        files: list[File] | None = None,
        output_config: StructuredOutputConfig | None = None,
        conversation: Conversation | None = None,
        conversation_id: str | None = None,
        store: ConversationStore | None = None,
    ) -> AgentRunResult:

        if (conversation_id is None) != (store is None):
            raise ValueError("conversation_id and store must be provided together.")

        if store is not None and conversation_id is not None:
            if conversation is not None:
                raise ValueError(
                    "Pass either an explicit conversation or a conversation_id "
                    "+ a store, not both."
                )

            conversation = store.load(conversation_id)

        if conversation is None:
            conversation = Conversation(system_prompt=self.system_prompt)

        result = self.agent.run(
            conversation=conversation,
            text=text,
            files=files,
            output_config=output_config,
        )

        if (
            store is not None
            and conversation_id is not None
            and result.status == AgentRunStatus.COMPLETED
        ):
            store.save(conversation_id, conversation)

        return result
