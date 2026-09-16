from pathlib import Path

from domain.model_config import ModelConfig
from infra.globai.client import GlobAIClient
from agent.main_agent import MainAgent
from agent.tool_registry import ToolRegistry
# from domain.file import File
from infra.workspace import Workspace

from tools.file_reader import create_read_file_tool
from tools.calculator import calculator
from tools.directory import create_list_directory_tool
from tools.file_writer import create_write_file_tool
from tools.file_exists import create_file_exists_tool
from tools.http import http_get_tool

def main():

    client = GlobAIClient(
        config=ModelConfig(
            model_name='openai/gpt-5.6-luna'
        )
    )

    workspace = Workspace(
        Path(__file__).parent
    )
    registry = ToolRegistry()
    registry.register(calculator)
    registry.register(create_read_file_tool(workspace))
    registry.register(create_list_directory_tool(workspace))
    registry.register(create_write_file_tool(workspace))
    registry.register(create_file_exists_tool(workspace))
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
                'leé tools/calculator.py'
                'qué archivos hay dentro de tools?'
                'existe existente.py?'
                'Creá lab/test_workspace.txt con el texto "workspace test".'
                'leé ../../archivo.txt.'
            )
        )
    )

if __name__ == '__main__':
    main()