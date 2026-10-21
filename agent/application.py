from agent.conversation import Conversation
from agent.main_agent import MainAgent
from agent.tool_registry import ToolRegistry
from agent.context import ContextBuilder
from agent.agent_observer import AgentObserver
from domain.model import Model
from domain.file import File
from domain.agent_run_result import AgentRunResult
from domain.structured_output_config import StructuredOutputConfig


class AgentApplication:
    """Public application interface for running an agent."""

    def __init__(
        self,
        model: Model,
        tool_registry: ToolRegistry,
        context_builder: ContextBuilder,
        max_steps: int = 100,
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
