import base64
import json
from typing import Any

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
            content = []

            if message.text:
                content.append(
                    {
                        "type": "text",
                        "text": message.text,
                    }
                )

            if message.files:
                for file in message.files:
                    content.append(
                        {
                            "type": "image_url",
                            "image_url": (
                                f"data:{file.mime_type};base64,"
                                f"{base64.b64encode(file.read_bytes()).decode('utf-8')}"
                            ),
                        }
                    )

            return {
                "role": "user",
                "content": content,
            }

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
