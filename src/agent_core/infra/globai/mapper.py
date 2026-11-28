import base64
import json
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
from agent_core.domain.structured_output_config import StructuredOutputConfig
from agent_core.domain.tool import Tool
from agent_core.domain.tool_call import ToolCall


class GlobAIMapper:
    def format_message(self, message: Message) -> dict:

        if isinstance(message, SystemMessage):
            return {
                "role": "system",
                "content": message.content,
            }

        if isinstance(message, UserMessage):
            content: list[dict[str, Any]] = []
            if message.text:
                content.append({"type": "text", "text": message.text})
            for attachment in message.attachments or []:
                content.extend(self.format_part(part) for part in attachment.parts)
            if not content:
                raise ValueError("A user message needs text or attachment parts.")
            return {"role": "user", "content": content}

        if isinstance(message, AssistantMessage):
            formatted_message: dict[str, Any] = {
                "role": "assistant",
                "content": message.content,
            }

            if message.tool_calls:
                formatted_message["tool_calls"] = [
                    self.format_tool_call(tool_call) for tool_call in message.tool_calls
                ]

            return formatted_message

        if isinstance(message, ToolMessage):
            return {
                "role": "tool",
                "tool_call_id": message.tool_call_id,
                "content": message.content,
            }

        raise TypeError(f"Unsupported message type: {type(message).__name__}")

    def format_tool(self, tool: Tool) -> dict:

        return {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters_schema,
            },
        }

    def format_tool_call(self, tool_call: ToolCall) -> dict:

        return {
            "id": tool_call.id,
            "type": "function",
            "function": {
                "name": tool_call.name,
                "arguments": json.dumps(tool_call.arguments),
            },
        }

    def map_tool_call(self, tool_call: dict) -> ToolCall:

        function = tool_call["function"]

        return ToolCall(
            id=tool_call["id"],
            name=function["name"],
            arguments=json.loads(function["arguments"]),
        )

    def format_response_format(
        self,
        output_config: StructuredOutputConfig,
    ) -> dict:
        return {
            "type": "json_schema",
            "json_schema": {
                "name": output_config.name,
                "description": output_config.description,
                "schema": output_config.schema,
                "strict": False,
            },
        }

    def format_part(self, part: ContentPart) -> dict[str, Any]:
        if isinstance(part, TextPart):
            return {"type": "text", "text": part.text}

        if isinstance(part, ImagePart):
            return {
                "type": "image_url",
                "image_url": {"url": _data_uri(part.media_type, part.data)},
            }

        if isinstance(part, DocumentPart):
            return {
                "type": "file",
                "file": {
                    "filename": part.name,
                    "file_data": _data_uri(part.media_type, part.data),
                },
            }

        raise TypeError(f"Unsupported content part: {type(part).__name__}")


def _data_uri(media_type: str, data: bytes) -> str:
    return f"data:{media_type};base64,{base64.b64encode(data).decode('ascii')}"
