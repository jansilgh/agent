import requests

from agent_core.domain.message import Message
from agent_core.domain.model_config import ModelConfig
from agent_core.domain.model_error import ModelProviderError, ModelProviderResponseError
from agent_core.domain.model_response import ModelResponse
from agent_core.domain.structured_output_config import StructuredOutputConfig
from agent_core.domain.tool import Tool
from agent_core.domain.usage import Usage
from agent_core.infra.globai.mapper import GlobAIMapper
from agent_core.infra.http_retry import request_with_retry
from agent_core.infra.usage_mapper import as_token_count


class GlobAIClient:
    def __init__(
        self,
        config: ModelConfig,
        base_url: str,
        api_token: str,
    ):
        self.config = config
        self.mapper = GlobAIMapper()
        self.base_url = base_url.rstrip("/")
        self.api_token = api_token

        if not self.base_url:
            raise ValueError("base_url must not be empty.")

        if not self.api_token:
            raise ValueError("api_token must not be empty.")

        self.headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }

    def chat(
        self,
        messages: list[Message],
        tools: list[Tool] | None = None,
        output_config: StructuredOutputConfig | None = None,
    ) -> ModelResponse:
        url = f"{self.base_url}/v1/chat/completions"

        formatted_messages = [
            self.mapper.format_message(message) for message in messages
        ]

        payload = {
            "model": self.config.model_name,
            "messages": formatted_messages,
            "stream": self.config.stream,
            "temperature": self.config.temperature,
            "reasoning_effort": self.config.reasoning_effort,
            "max_tokens": self.config.max_tokens,
        }

        if tools:
            payload["tools"] = [self.mapper.format_tool(tool) for tool in tools]

        if (
            output_config is not None
            and self.config.native_structured_output
            and not tools
        ):
            payload["response_format"] = self.mapper.format_response_format(
                output_config
            )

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
                "GlobAI request timed out.",
                category="timeout",
            ) from exc

        except requests.ConnectionError as exc:
            raise ModelProviderError(
                "Could not connect to GlobAI.",
                category="connection_error",
            ) from exc

        except requests.RequestException as exc:
            raise ModelProviderError(
                "GlobAI request failed.",
                category="request_error",
            ) from exc

        if not response.ok:
            status_code = response.status_code

            if status_code in (401, 403):
                category = "authentication_error"
                message = "GlobAI rejected the request credentials or permissions."
            elif status_code == 429:
                category = "rate_limit"
                message = "GlobAI rate limit exceeded."
            elif status_code >= 500:
                category = "provider_server_error"
                message = "GlobAI reported a server error."
            else:
                category = "http_error"
                message = "GlobAI rejected the request."

            raise ModelProviderError(
                message,
                category=category,
                status_code=status_code,
            )

        try:
            data = response.json()
        except requests.exceptions.JSONDecodeError as exc:
            raise ModelProviderResponseError("GlobAI returned invalid JSON.") from exc

        try:
            choices = data["choices"]

            if not isinstance(choices, list) or not choices:
                raise ValueError("Missing choices.")

            choice = choices[0]
            message = choice["message"]

            if not isinstance(message, dict):
                raise ValueError("Invalid message.")

            raw_tool_calls = message.get("tool_calls", [])

            if not isinstance(raw_tool_calls, list):
                raise ValueError("Invalid tool calls.")

            tool_calls = [
                self.mapper.map_tool_call(tool_call) for tool_call in raw_tool_calls
            ]

            usage_data = data.get("usage")
            usage = None

            if isinstance(usage_data, dict) and usage_data:
                input_tokens = as_token_count(usage_data.get("prompt_tokens"))
                completion_tokens = as_token_count(usage_data.get("completion_tokens"))
                completion_details = usage_data.get("completion_tokens_details")

                reasoning_tokens = as_token_count(
                    completion_details.get("reasoning_tokens")
                    if isinstance(completion_details, dict) and completion_details
                    else None
                )

                usage = Usage(
                    input_tokens=input_tokens,
                    output_tokens=completion_tokens,
                    reasoning_tokens=reasoning_tokens,
                )

            return ModelResponse(
                content=message.get("content"),
                tool_calls=tool_calls,
                finish_reason=choice.get("finish_reason"),
                usage=usage,
            )

        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ModelProviderResponseError(
                "GlobAI returned a response with an invalid structure."
            ) from exc
