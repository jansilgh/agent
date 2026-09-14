from pathlib import Path

from domain.model_config import ModelConfig
from infra.globai.client import GlobAIClient
from agent.main_agent import MainAgent
from agent.tool_registry import ToolRegistry
from domain.file import File
from tools.calculator import calculator

def main():

    client = GlobAIClient(
        config=ModelConfig(
            model_name='openai/gpt-5.6-luna'
        )
    )

    registry = ToolRegistry()
    registry.register(calculator)

    agent = MainAgent(
        model=client,
        tool_registry=registry,
        system_prompt=(
            'You are a helpful assistant.\nUse tools when needed.'
        ),
    )

    images = [
        File(
            Path('lab/files/elgato.jpg')
        ),
        File(
            Path('lab/files/el_chat2.jpg')
        )
    ]

    print(
        agent.run(
            text_content='calculá cuánto es ciento treinta y siete por setecientos treinta y uno, contame algo curioso sobre los números involucrados,y describí las imágenes',
            files_content=images
        )
    )
    print(
        agent.run(
            text_content='sind die Katzen schön?'
        )
    )

if __name__ == '__main__':
    main()