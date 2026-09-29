from pathlib import Path

from agent.tool_registry import ToolRegistry
from agent.conversation import Conversation
from agent.context import ContextBuilder
from agent.main_agent import MainAgent
from domain.model_config import ModelConfig
# from domain.file import File
from infra.globai.client import GlobAIClient
from infra.gemini.client import GeminiClient
from infra.workspace import Workspace

# from tools.file_reader import create_read_file_tool
from tools.calculator import calculator
# from tools.directory import create_list_directory_tool
# from tools.file_writer import create_write_file_tool
# from tools.file_exists import create_file_exists_tool
# from tools.json_reader import create_read_json_tool
# from tools.http import http_get_tool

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

    registry = ToolRegistry()
    registry.register(calculator)

    context_builder = ContextBuilder()

    agent = MainAgent(
        model=client,
        tool_registry=registry,
        context_builder=context_builder,
    )

    conversation = Conversation(
        system_prompt=(
            'You are a helpful assistant.\n'
            'Use tools when needed.\n'
            'Your responses are read in a CMD console. Use ANSI escape sequences, not Markdown as you normally would..'
        ),
    )

    print(
        agent.run(
            conversation=conversation,
            text='What does \\lim_{n\\rightarrow\\infty}\\sum_{i=0}^{n}\\frac{1}{i^{2}} apparently converge to if you perform enough calculations?'
        )
    )

    print(
        agent.run(
            conversation=conversation,
            text='what did you just do? tell me some curiosity about the topics involved'
        )
    )

if __name__ == '__main__':
    main()