import os
import requests
from dotenv import load_dotenv

from domain.message import (
    Message,
    SystemMessage,
)
from domain.tool import Tool
from domain.model_config import ModelConfig
from domain.model_response import ModelResponse
from domain.model_error import (
    ModelProviderError,
    ModelProviderResponseError
)
from infra.gemini.mapper import GeminiMapper
from infra.http_retry import request_with_retry

load_dotenv()


class GeminiClient:

    def __init__(
            self,
            config: ModelConfig
    ):
        self.base_url = os.getenv('GEMINI_BASE_URL')
        self.api_key = os.getenv('GEMINI_API_KEY')

        if not self.base_url:
            raise ValueError(
                'GEMINI_BASE_URL is not configured.'
            )

        if not self.api_key:
            raise ValueError(
                'GEMINI_API_KEY is not configured.'
            )

        self.config = config
        self.mapper = GeminiMapper()

        self.headers = {
            'x-goog-api-key': self.api_key,
            'Content-Type': 'application/json',
        }

    def chat(
            self,
            messages: list[Message],
            tools: list[Tool] | None = None
    ) -> ModelResponse:

        url = (
            f'{self.base_url}/models/'
            f'{self.config.model_name}:generateContent'
        )

        system_instruction = None
        contents = []

        for message in messages:

            if isinstance(message, SystemMessage):
                if system_instruction is not None:
                    raise ValueError(
                        'Only one SystemMessage is supported.'
                    )

                system_instruction = {
                    'parts': [
                        {
                            'text': message.content
                        }
                    ]
                }

                continue

            contents.append(
                self.mapper.format_message(message)
            )

        payload = {
            'contents': contents,
            'generationConfig': {
                'temperature': self.config.temperature,
                'maxOutputTokens': self.config.max_tokens,
            },
        }

        if system_instruction is not None:
            payload['systemInstruction'] = system_instruction

        if tools:
            payload['tools'] = [
                self.mapper.format_tool(tool)
                for tool in tools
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
                'Gemini request timed out.',
                category='timeout',
            ) from exc

        except requests.ConnectionError as exc:
            raise ModelProviderError(
                'Could not connect to Gemini.',
                category='connection_error',
            ) from exc

        except requests.RequestException as exc:
            raise ModelProviderError(
                'Gemini request failed.',
                category='request_error',
            ) from exc

        if not response.ok:
            status_code = response.status_code

            if status_code in (401, 403):
                category = 'authentication_error'
                message = 'Gemini rejected the request credentials or permissions.'
            elif status_code == 429:
                category = 'rate_limit'
                message = 'Gemini rate limit exceeded.'
            elif status_code >= 500:
                category = 'provider_server_error'
                message = 'Gemini reported a server error.'
            else:
                category = 'http_error'
                message = 'Gemini rejected the request.'

            raise ModelProviderError(
                message,
                category=category,
                status_code=status_code,
            )

        try:
            data = response.json()
        except requests.exceptions.JSONDecodeError as exc:
            raise ModelProviderResponseError(
                'Gemini returned invalid JSON.'
            ) from exc

        try:
            return self.mapper.map_response(data)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ModelProviderResponseError(
                'Gemini returned a response with an invalid structure.'
            ) from exc