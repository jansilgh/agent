import base64
from typing import Any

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


class GeminiMapper:

    def format_message(
            self,
            message: Message
    ) -> dict:

        if isinstance(message, SystemMessage):
            raise ValueError(
                'SystemMessage must be formatted as systemInstruction.'
            )

        if isinstance(message, UserMessage):
            parts: list[dict[str, Any]] = []

            if message.text:
                parts.append(
                    {
                        'text': message.text
                    }
                )

            if message.files:
                for file in message.files:
                    parts.append(
                        {
                            'inlineData': {
                                'mimeType': file.mime_type,
                                'data': base64.b64encode(
                                    file.read_bytes()
                                ).decode('utf-8')
                            }
                        }
                    )

            return {
                'role': 'user',
                'parts': parts
            }

        if isinstance(message, AssistantMessage):
            parts = []

            if message.content:
                parts.append(
                    {
                        'text': message.content
                    }
                )

            thought_signatures = {}

            if message.metadata:
                thought_signatures = message.metadata.get(
                    'thought_signatures',
                    {}
                )

            for tool_call in message.tool_calls:
                function_call_part: dict[str, Any] = {
                    'functionCall': {
                        'id': tool_call.id,
                        'name': tool_call.name,
                        'args': tool_call.arguments
                    }
                }

                thought_signature = thought_signatures.get(
                    tool_call.id
                )

                if thought_signature:
                    function_call_part['thoughtSignature'] = (
                        thought_signature
                    )

                parts.append(
                    function_call_part
                )

            return {
                'role': 'model',
                'parts': parts
            }

        if isinstance(message, ToolMessage):
            return {
                'role': 'user',
                'parts': [
                    {
                        'functionResponse': {
                            'id': message.tool_call_id,
                            'name': message.tool_name,
                            'response': {
                                'result': message.content
                            }
                        }
                    }
                ]
            }

        raise TypeError(
            f'Unsupported message type: {type(message).__name__}'
        )

    def format_tool(
            self,
            tool: Tool
    ) -> dict:

        return {
            'functionDeclarations': [
                {
                    'name': tool.name,
                    'description': tool.description,
                    'parameters': self.format_schema(
                        tool.parameters_schema
                    )
                }
            ]
        }

    def map_tool_call(
            self,
            function_call: dict,
            tool_call_id: str
    ) -> ToolCall:

        return ToolCall(
            id=tool_call_id,
            name=function_call['name'],
            arguments=function_call.get(
                'args',
                {}
            )
        )

    def map_response(
            self,
            data: dict
    ) -> ModelResponse:

        candidates = data.get('candidates', [])

        if not candidates:
            raise ValueError(
                'Gemini response contains no candidates.'
            )

        candidate = candidates[0]

        content = candidate.get(
            'content',
            {}
        )

        text_parts = []
        tool_calls = []
        thought_signatures = {}

        for index, part in enumerate(
                content.get('parts', [])
        ):

            if 'text' in part:
                text_parts.append(
                    part['text']
                )

            if 'functionCall' in part:
                function_call = part['functionCall']

                tool_call_id = function_call.get(
                    'id',
                    f'gemini-tool-call-{index}'
                )

                tool_calls.append(
                    self.map_tool_call(
                        function_call=function_call,
                        tool_call_id=tool_call_id
                    )
                )

                if 'thoughtSignature' in part:
                    thought_signatures[tool_call_id] = (
                        part['thoughtSignature']
                    )

        content_text = (
            ''.join(text_parts)
            if text_parts
            else None
        )

        return ModelResponse(
            content=content_text,
            tool_calls=tool_calls,
            finish_reason=candidate.get(
                'finishReason'
            ),
            metadata={
                'thought_signatures': thought_signatures
            }
        )

    def format_schema(
            self,
            schema: dict
    ) -> dict:

        formatted_schema = {
            key: value
            for key, value in schema.items()
            if key != 'additionalProperties'
        }

        if 'properties' in formatted_schema:
            formatted_schema['properties'] = {
                name: self.format_schema(property_schema)
                for name, property_schema
                in formatted_schema['properties'].items()
            }

        if 'items' in formatted_schema:
            formatted_schema['items'] = self.format_schema(
                formatted_schema['items']
            )

        return formatted_schema