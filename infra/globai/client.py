import os
import requests
from dotenv import load_dotenv

from domain.message import Message
from domain.tool import Tool
from domain.model_config import ModelConfig
from domain.model_response import ModelResponse
from domain.model_error import (
    ModelProviderError,
    ModelProviderResponseError
)
from infra.globai.mapper import GlobAIMapper
from infra.http_retry import request_with_retry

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

        try:
            response = request_with_retry(
                lambda: requests.get(
                    url,
                    headers=self.headers,
                    params=params,
                    timeout=self.config.timeout,
                ),
                max_attempts=self.config.max_attempts,
            )

        except requests.Timeout as exc:
            raise ModelProviderError(
                'GlobAI model-list request timed out.',
                category='timeout',
            ) from exc

        except requests.ConnectionError as exc:
            raise ModelProviderError(
                'Could not connect to GlobAI.',
                category='connection_error',
            ) from exc

        except requests.RequestException as exc:
            raise ModelProviderError(
                'GlobAI model-list request failed.',
                category='request_error',
            ) from exc

        if not response.ok:
            status_code = response.status_code

            if status_code in (401, 403):
                category = 'authentication_error'
                message = 'GlobAI rejected the request credentials or permissions.'
            elif status_code == 429:
                category = 'rate_limit'
                message = 'GlobAI rate limit exceeded.'
            elif status_code >= 500:
                category = 'provider_server_error'
                message = 'GlobAI reported a server error.'
            else:
                category = 'http_error'
                message = 'GlobAI rejected the request.'

            raise ModelProviderError(
                message,
                category=category,
                status_code=status_code,
            )

        try:
            return response.json()
        except requests.exceptions.JSONDecodeError as exc:
            raise ModelProviderResponseError(
                'GlobAI returned invalid JSON while listing models.'
            ) from exc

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
            response = request_with_retry(
                lambda: requests.post(
                    url,
                    headers=self.headers,
                    json=payload,
                    timeout=self.config.timeout,
                ),
                max_attempts=self.config.max_attempts,
            )

        except requests.Timeout as exc:
            raise ModelProviderError(
                'GlobAI request timed out.',
                category='timeout',
            ) from exc

        except requests.ConnectionError as exc:
            raise ModelProviderError(
                'Could not connect to GlobAI.',
                category='connection_error',
            ) from exc

        except requests.RequestException as exc:
            raise ModelProviderError(
                'GlobAI request failed.',
                category='request_error',
            ) from exc

        if not response.ok:
            status_code = response.status_code

            if status_code in (401, 403):
                category = 'authentication_error'
                message = 'GlobAI rejected the request credentials or permissions.'
            elif status_code == 429:
                category = 'rate_limit'
                message = 'GlobAI rate limit exceeded.'
            elif status_code >= 500:
                category = 'provider_server_error'
                message = 'GlobAI reported a server error.'
            else:
                category = 'http_error'
                message = 'GlobAI rejected the request.'

            raise ModelProviderError(
                message,
                category=category,
                status_code=status_code,
            )

        try:
            data = response.json()
        except requests.exceptions.JSONDecodeError as exc:
            raise ModelProviderResponseError(
                'GlobAI returned invalid JSON.'
            ) from exc

        try:
            choices = data['choices']

            if not isinstance(choices, list) or not choices:
                raise ValueError('Missing choices.')

            choice = choices[0]
            message = choice['message']

            if not isinstance(message, dict):
                raise ValueError('Invalid message.')

            raw_tool_calls = message.get('tool_calls', [])

            if not isinstance(raw_tool_calls, list):
                raise ValueError('Invalid tool calls.')

            tool_calls = [
                self.mapper.map_tool_call(tool_call)
                for tool_call in raw_tool_calls
            ]

            return ModelResponse(
                content=message.get('content'),
                tool_calls=tool_calls,
                finish_reason=choice.get('finish_reason'),
            )

        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ModelProviderResponseError(
                'GlobAI returned a response with an invalid structure.'
            ) from exc
