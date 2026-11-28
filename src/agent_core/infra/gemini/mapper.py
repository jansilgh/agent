import base64
from typing import Any

from agent_core.domain.content_part import (
    ContentPart,
    DocumentPart,
    ImagePart,
    TextPart,
)
from agent_core.domain.message import (
    AssistantMessage,
    Message,
    SystemMessage,
    ToolMessage,
    UserMessage,
)
from agent_core.domain.model_response import ModelResponse
from agent_core.domain.tool import Tool
from agent_core.domain.tool_call import ToolCall
from agent_core.domain.usage import Usage
from agent_core.infra.usage_mapper import as_token_count

_RESPONSE_SCHEMA_KEYS = frozenset(
    {
        "type",
        "format",
        "description",
        "nullable",
        "enum",
        "properties",
        "required",
        "items",
        "minItems",
        "maxItems",
        "minimum",
        "maximum",
        "anyOf",
        "propertyOrdering",
    }
)


class GeminiMapper:
    def format_message(self, message: Message) -> dict:

        if isinstance(message, SystemMessage):
            raise ValueError("SystemMessage must be formatted as systemInstruction.")

        if isinstance(message, UserMessage):
            parts: list[dict[str, Any]] = []
            if message.text:
                parts.append({"text": message.text})
            for attachment in message.attachments or []:
                parts.extend(self.format_part(part) for part in attachment.parts)
            if not parts:
                raise ValueError("A user message needs text or attachment parts.")
            return {"role": "user", "parts": parts}

        if isinstance(message, AssistantMessage):
            parts = []

            if message.content:
                parts.append({"text": message.content})

            thought_signatures = {}

            if message.metadata:
                thought_signatures = message.metadata.get("thought_signatures", {})

            for tool_call in message.tool_calls:
                function_call_part: dict[str, Any] = {
                    "functionCall": {
                        "id": tool_call.id,
                        "name": tool_call.name,
                        "args": tool_call.arguments,
                    }
                }

                thought_signature = thought_signatures.get(tool_call.id)

                if thought_signature:
                    function_call_part["thoughtSignature"] = thought_signature

                parts.append(function_call_part)

            return {"role": "model", "parts": parts}

        if isinstance(message, ToolMessage):
            return {
                "role": "user",
                "parts": [
                    {
                        "functionResponse": {
                            "id": message.tool_call_id,
                            "name": message.tool_name,
                            "response": {"result": message.content},
                        }
                    }
                ],
            }

        raise TypeError(f"Unsupported message type: {type(message).__name__}")

    def format_tool(self, tool: Tool) -> dict:

        return {
            "functionDeclarations": [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": self.format_schema(tool.parameters_schema),
                }
            ]
        }

    def map_tool_call(self, function_call: dict, tool_call_id: str) -> ToolCall:

        return ToolCall(
            id=tool_call_id,
            name=function_call["name"],
            arguments=function_call.get("args", {}),
        )

    def map_response(self, data: dict) -> ModelResponse:

        candidates = data.get("candidates", [])

        if not candidates:
            raise ValueError("Gemini response contains no candidates.")

        candidate = candidates[0]

        content = candidate.get("content", {})

        usage_metadata = data.get("usageMetadata")
        usage = None

        if isinstance(usage_metadata, dict) and usage_metadata:
            input_tokens = as_token_count(usage_metadata.get("promptTokenCount"))
            candidate_tokens = as_token_count(
                usage_metadata.get("candidatesTokenCount")
            )
            reasoning_tokens = as_token_count(usage_metadata.get("thoughtsTokenCount"))

            if candidate_tokens is not None or reasoning_tokens is not None:
                output_tokens = (candidate_tokens or 0) + (reasoning_tokens or 0)
            else:
                output_tokens = None

            usage = Usage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                reasoning_tokens=reasoning_tokens,
            )

        text_parts = []
        tool_calls = []
        thought_signatures = {}

        for index, part in enumerate(content.get("parts", [])):
            if "text" in part:
                text_parts.append(part["text"])

            if "functionCall" in part:
                function_call = part["functionCall"]

                tool_call_id = function_call.get("id", f"gemini-tool-call-{index}")

                tool_calls.append(
                    self.map_tool_call(
                        function_call=function_call, tool_call_id=tool_call_id
                    )
                )

                if "thoughtSignature" in part:
                    thought_signatures[tool_call_id] = part["thoughtSignature"]

        content_text = "".join(text_parts) if text_parts else None

        return ModelResponse(
            content=content_text,
            tool_calls=tool_calls,
            finish_reason=candidate.get("finishReason"),
            metadata={"thought_signatures": thought_signatures},
            usage=usage,
        )

    def format_schema(self, schema: dict) -> dict:

        formatted_schema = {
            key: value for key, value in schema.items() if key != "additionalProperties"
        }

        if "properties" in formatted_schema:
            formatted_schema["properties"] = {
                name: self.format_schema(property_schema)
                for name, property_schema in formatted_schema["properties"].items()
            }

        if "items" in formatted_schema:
            formatted_schema["items"] = self.format_schema(formatted_schema["items"])

        return formatted_schema

    def format_response_schema(self, schema: dict) -> dict:
        """Reduce a JSON Schema to the subset accepted by Gemini's responseSchema.

        Unsupported keywords are dropped. The local validator still enforces
        the full schema, so dropping them only weakens provider-side guidance.
        """
        if "$ref" in schema:
            raise ValueError(
                "Native Gemini schema enforcement does not support $ref. "
                "Inline the definition or disable native_structured_output."
            )

        result: dict = {}

        for key, value in schema.items():
            if key not in _RESPONSE_SCHEMA_KEYS:
                continue

            if key == "properties":
                result[key] = {
                    name: self.format_response_schema(sub_schema)
                    for name, sub_schema in value.items()
                }

            elif key == "items":
                result[key] = self.format_response_schema(value)

            elif key == "anyOf":
                result[key] = [self.format_response_schema(item) for item in value]

            elif key == "type" and isinstance(value, list):
                non_null = [item for item in value if item != "null"]

                if len(non_null) == 1:
                    result["type"] = non_null[0]

                if "null" in value:
                    result["nullable"] = True

            else:
                result[key] = value

        return result

    def format_part(self, part: ContentPart) -> dict[str, Any]:
        if isinstance(part, TextPart):
            return {"text": part.text}
        if isinstance(part, (ImagePart, DocumentPart)):
            return {
                "inlineData": {
                    "mimeType": part.media_type,
                    "data": base64.b64encode(part.data).decode("ascii"),
                }
            }
        raise TypeError(f"Unsupported content part: {type(part).__name__}")
