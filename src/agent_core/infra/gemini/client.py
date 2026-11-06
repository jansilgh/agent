from typing import Any

import requests

from agent_core.domain.message import (
    Message,
    SystemMessage,
)
from agent_core.domain.model_config import ModelConfig
from agent_core.domain.model_error import ModelProviderError, ModelProviderResponseError
from agent_core.domain.model_response import ModelResponse
from agent_core.domain.structured_output_config import StructuredOutputConfig
from agent_core.domain.tool import Tool
from agent_core.infra.gemini.mapper import GeminiMapper
from agent_core.infra.http_retry import request_with_retry


class GeminiClient:
    def __init__(
        self,
        config: ModelConfig,
        base_url: str,
        api_key: str,
    ):
        self.config = config
        self.mapper = GeminiMapper()
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

        if not self.base_url:
            raise ValueError("base_url must not be empty.")

        if not self.api_key:
            raise ValueError("api_key must not be empty.")

        self.headers = {
            "x-goog-api-key": self.api_key,
            "Content-Type": "application/json",
        }

    def chat(
        self,
        messages: list[Message],
        tools: list[Tool] | None = None,
        output_config: StructuredOutputConfig | None = None,
    ) -> ModelResponse:

        url = f"{self.base_url}/models/{self.config.model_name}:generateContent"

        system_instruction = None
        contents = []

        for message in messages:
            if isinstance(message, SystemMessage):
                if system_instruction is not None:
                    raise ValueError("Only one SystemMessage is supported.")

                system_instruction = {"parts": [{"text": message.content}]}

                continue

            contents.append(self.mapper.format_message(message))

        generation_config: dict[str, Any] = {
            "temperature": self.config.temperature,
            "maxOutputTokens": self.config.max_tokens,
        }

        if (
            output_config is not None
            and self.config.native_structured_output
            and not tools
        ):
            generation_config["responseMimeType"] = "application/json"
            generation_config["responseSchema"] = self.mapper.format_response_schema(
                output_config.schema
            )

        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": generation_config,
        }

        if system_instruction is not None:
            payload["systemInstruction"] = system_instruction

        if tools:
            payload["tools"] = [self.mapper.format_tool(tool) for tool in tools]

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
                "Gemini request timed out.",
                category="timeout",
            ) from exc

        except requests.ConnectionError as exc:
            raise ModelProviderError(
                "Could not connect to Gemini.",
                category="connection_error",
            ) from exc

        except requests.RequestException as exc:
            raise ModelProviderError(
                "Gemini request failed.",
                category="request_error",
            ) from exc

        if not response.ok:
            status_code = response.status_code

            if status_code in (401, 403):
                category = "authentication_error"
                error_message = (
                    "Gemini rejected the request credentials or permissions."
                )
            elif status_code == 429:
                category = "rate_limit"
                error_message = "Gemini rate limit exceeded."
            elif status_code >= 500:
                category = "provider_server_error"
                error_message = "Gemini reported a server error."
            else:
                category = "http_error"
                error_message = "Gemini rejected the request."

            raise ModelProviderError(
                error_message,
                category=category,
                status_code=status_code,
            )

        try:
            data = response.json()
        except requests.exceptions.JSONDecodeError as exc:
            raise ModelProviderResponseError("Gemini returned invalid JSON.") from exc

        try:
            return self.mapper.map_response(data)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ModelProviderResponseError(
                "Gemini returned a response with an invalid structure."
            ) from exc
