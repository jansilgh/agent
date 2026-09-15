from pathlib import Path

from domain.model_config import ModelConfig
from infra.globai.client import GlobAIClient
from agent.main_agent import MainAgent
from agent.tool_registry import ToolRegistry
from domain.file import File

from tools.file_reader import read_file_tool
from tools.calculator import calculator
from tools.directory import list_directory_tool
from tools.file_writer import write_file_tool
from tools.file_exists import file_exists_tool
from tools.http import http_get_tool

def main():

    client = GlobAIClient(
        config=ModelConfig(
            model_name='openai/gpt-5.6-luna'
        )
    )

    registry = ToolRegistry()
    registry.register(calculator)
    registry.register(read_file_tool)
    registry.register(list_directory_tool)
    registry.register(write_file_tool)
    registry.register(file_exists_tool)
    registry.register(http_get_tool)

    agent = MainAgent(
        model=client,
        tool_registry=registry,
        system_prompt=(
            'You are a helpful assistant.\nUse tools when needed.'
        ),
    )

    """images = [
        File(
            Path('lab/files/elgato.jpg')
        ),
        File(
            Path('lab/files/el_chat2.jpg')
        )
    ]"""

    """print(
        agent.run(
            text_content='calculá 137*731*5, contame algo curioso sobre los números involucrados,y describí las imágenes',
            files_content=images
        )
    )
    print(
        agent.run(
            text_content='sind die Katzen schön?'
        )
    )"""

    print(
        agent.run(
            text_content=(
                'buscá lo que hay en api.github.com y ponelo en un archivo en lab/'
            )
        )
    )

if __name__ == '__main__':
    main()