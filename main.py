from model import GlobAIClient
from agents.main_agent import MainAgent
from tools import registry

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

print(agent.run(
    'Me llamo hongo'
))

print(agent.run(
    'cómo mellamo?'
))