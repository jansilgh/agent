from pathlib import Path

from model import GlobAIClient
from agents.main_agent import MainAgent
from tools import registry
from domain.file import File

def main():

    client = GlobAIClient()

    agent = MainAgent(
        model=client,
        model_name='openai/gpt-5.6-luna',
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
            files_content=images,
        )
    )

if __name__ == '__main__':
    main()