from pathlib import Path

from agent.main_agent import MainAgent
from agent.tool_registry import ToolRegistry
from agent.conversation import Conversation
from agent.tool_factory import create_default_tool_registry
from agent.context import ContextBuilder
from domain.agent_run_result import AgentRunStatus
from domain.model_config import ModelConfig
from domain.structured_output_config import StructuredOutputConfig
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
        system_prompt=None,
    )

    result = agent.run(
        conversation=conversation,
        text="## Task\nClassify the following text into one of these categories:\nHappy; Sad; Neutral.\n"
             "## Text\ni got fired.",
        output_config=StructuredOutputConfig(
            schema={
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": [
                            "happy",
                            "neutral",
                            "sad",
                            "no_category"
                        ],
                    },
                    "reason": {
                        "type": "string",
                        "minLength": 1,
                    },
                },
                "required": ["category", "reason"],
                "additionalProperties": False,
            }
        ),
    )

    if result.status == AgentRunStatus.COMPLETED:
        print(result.structured_output)
    else:
        print(result.error)
        print(result)

    result = agent.run(
        conversation=conversation,
        text='what was the category for the last text?'
    )

    if result.status == AgentRunStatus.COMPLETED:
        print(result)
    else:
        print(result.error)
        print(result)

if __name__ == '__main__':
    main()