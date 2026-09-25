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
from infra.gemini.mapper import GeminiMapper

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

        response = requests.post(
            url,
            headers=self.headers,
            json=payload,
            timeout=self.config.timeout
        )

        if not response.ok:
            raise RuntimeError(
                f'Gemini API error {response.status_code}: '
                f'{response.text}'
            )

        data = response.json()

        return self.mapper.map_response(data)