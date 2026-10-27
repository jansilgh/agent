from agent_core.agent.agent_observer import AgentObserver
from agent_core.agent.context import ContextBuilder
from agent_core.agent.conversation import Conversation
from agent_core.agent.main_agent import MainAgent
from agent_core.agent.tool_registry import ToolRegistry
from agent_core.domain.agent_run_result import AgentRunResult
from agent_core.domain.file import File
from agent_core.domain.model import Model
from agent_core.domain.structured_output_config import StructuredOutputConfig


class AgentApplication:
    """Public application interface for running an agent."""

    def __init__(
        self,
        model: Model,
        tool_registry: ToolRegistry,
        context_builder: ContextBuilder,
        max_steps: int = 10,
        observer: AgentObserver | None = None,
        system_prompt: str | None = None,
    ):
        self.agent = MainAgent(
            model=model,
            tool_registry=tool_registry,
            context_builder=context_builder,
            max_steps=max_steps,
            observer=observer,
        )
        self.system_prompt = system_prompt

    def run(
        self,
        text: str,
        files: list[File] | None = None,
        output_config: StructuredOutputConfig | None = None,
        conversation: Conversation | None = None,
    ) -> AgentRunResult:
        if conversation is None:
            conversation = Conversation(
                system_prompt=self.system_prompt,
            )

        return self.agent.run(
            conversation=conversation,
            text=text,
            files=files,
            output_config=output_config,
        )
