from pathlib import Path

from model import GlobAIClient
from agents.main_agent import MainAgent
from tools import registry
from domain.file import File

def main():

    client = GlobAIClient(
        llm_name='openai/gpt-5.6-luna'
    )

    agent = MainAgent(
        model=client,
        tool_registry=registry,
        system_prompt=(
            'You are a helpful assistant.'
            'Use tools when needed.'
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
            text_content='calculá cuánto es 137*731 y describí las imágenes',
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