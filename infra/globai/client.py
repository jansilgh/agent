import os
import requests
from dotenv import load_dotenv

from domain.message import Message
from domain.tool import Tool
from domain.model_config import ModelConfig
from domain.model_response import ModelResponse
from domain.model_error import ModelProviderError
from infra.globai.mapper import GlobAIMapper

load_dotenv()

class GlobAIClient:

    def __init__(self, config: ModelConfig):
        self.base_url = os.getenv('GLOBAI_BASE_URL')
        self.api_token = os.getenv('GLOBAI_API_TOKEN')

        if not self.base_url:
            raise ValueError(
                'GLOBAI_BASE_URL is not configured.'
            )

        if not self.api_token:
            raise ValueError(
                'GLOBAI_API_TOKEN is not configured.'
            )

        self.config = config
        self.mapper = GlobAIMapper()

        self.headers = {
            'Authorization': f'Bearer {self.api_token}',
            'Content-Type': 'application/json'
        }

    def obtain_chat_models(self):
        url = f'{self.base_url}/v3/llm/providers'

        params = {
            'include': 'models',
            'type': 'chat'
        }

        response = requests.get(
            url,
            headers=self.headers,
            params=params,
            timeout=self.config.timeout
        )

        response.raise_for_status()

        return response.json()

    def chat(
            self,
            messages: list[Message],
            tools: list[Tool] | None =None
    ) -> ModelResponse:
        url = f'{self.base_url}/v1/chat/completions'

        formatted_messages = [
            self.mapper.format_message(message) for message in messages
        ]

        payload = {
            'model': self.config.model_name,
            'messages': formatted_messages,
            'stream': self.config.stream,
            'temperature': self.config.temperature,
            'reasoning_effort': self.config.reasoning_effort,
            'max_tokens': self.config.max_tokens,

        }

        if tools:
            payload['tools'] = [
                self.mapper.format_tool(tool) for tool in tools
            ]

        try:
            response = requests.post(
                url,
                headers=self.headers,
                json=payload,
                timeout=self.config.timeout,
            )
            response.raise_for_status()

        except requests.RequestException as exc:
            raise ModelProviderError(
                f'GlobAI request failed: {exc}'
            ) from exc

        try:
            data = response.json()
        except requests.exceptions.JSONDecodeError as exc:
            raise ModelProviderError(
                'GlobAI returned an invalid JSON response.'
            ) from exc

        choice = data['choices'][0]
        message = choice['message']

        tool_calls = [
            self.mapper.map_tool_call(tool_call) for tool_call in message.get('tool_calls', [])
        ]

        return ModelResponse(
            content=message.get('content'),
            tool_calls=tool_calls,
            finish_reason=choice.get('finish_reason')
        )
