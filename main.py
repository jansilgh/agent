from pathlib import Path

from agent.main_agent import MainAgent
from agent.tool_registry import ToolRegistry
from agent.conversation import Conversation
from agent.tool_factory import create_default_tool_registry
from agent.context import ContextBuilder
from domain.agent_run_result import AgentRunStatus
from domain.model_config import ModelConfig
# from domain.file import File
from infra.globai.client import GlobAIClient
from infra.gemini.client import GeminiClient
from infra.workspace import Workspace
from tools.http import http_get_tool


def main():
    client = GeminiClient(
        config=ModelConfig(
            model_name='gemini-3.5-flash-lite'
        )
    )
#    client = GlobAIClient(
#        config=ModelConfig(
#            model_name='openai/gpt-5.6-luna'
#        )
#    )

    workspace = Workspace('lab')

    registry = create_default_tool_registry(
        workspace=workspace,
    )

    registry.register(http_get_tool)

    context_builder = ContextBuilder()

    agent = MainAgent(
        model=client,
        tool_registry=registry,
        context_builder=context_builder,
        max_steps=30
    )

    conversation = Conversation(
        system_prompt=(
            'You are a helpful assistant.\n'
            'Use tools when needed.'
        ),
    )

    result = agent.run(
        conversation=conversation,
        text='what time is it now in Montevideo? Put it in /output'
    )

    if result.status == AgentRunStatus.COMPLETED:
        print(result.response)

if __name__ == '__main__':
    main()