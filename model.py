import os
import requests
from dotenv import load_dotenv
import json

from domain.message import (ToolCall, SystemMessage, UserMessage, AssistantMessage, ToolMessage)
from domain.model_response import ModelResponse

load_dotenv()

class GlobAIClient:

    def __init__(self, model_name):
        self.base_url = os.environ['GLOBAI_BASE_URL']
        self.api_token = os.environ['GLOBAI_API_TOKEN']
        self.model_name = model_name

        self.headers = {
            'Authorization': f'Bearer {self.api_token}',
            'Content-Type': 'application/json'
        }

    def _format_message(self, message):

        if isinstance(message, SystemMessage):
            return {
                'role': 'system',
                'content': message.content,
            }

        if isinstance(message, UserMessage):
            content = []

            if message.text:
                content.append(
                    {
                        'type': 'text',
                        'text': message.text,
                    },
                )

            if message.files:
                for file in message.files:
                    content.append(
                        {
                            'type': 'image_url',
                            'image_url': file.to_data_url()
                        }
                    )

            return {
                'role': 'user',
                'content': content,
            }

        if isinstance(message, AssistantMessage):

            formatted_message = {
                'role': 'assistant',
                'content': message.content,
            }

            if message.tool_calls:
                formatted_message['tool_calls'] = [
                    self._format_tool_call(tool_call) for tool_call in message.tool_calls
                ]

            return formatted_message

        if isinstance(message, ToolMessage):
            return {
                'role': 'tool',
                'tool_call_id': message.tool_call_id,
                'content': message.content,
            }
        raise TypeError(
            f'Unsupported message type: {type(message).__name__}'
        )

    def _map_tool_call(self, tool_call):
        function = tool_call['function']

        return ToolCall(
            id=tool_call['id'],
            name=function['name'],
            arguments=json.loads(
                function['arguments']
            ),
        )

    def _format_tool_call(self, tool_call: ToolCall):
        return {
            'id': tool_call.id,
            'type': 'function',
            'function': {
                'name': tool_call.name,
                'arguments': json.dumps(
                    tool_call.arguments
                ),
            },
        }

    def obtain_chat_models(self):
        url = f'{self.base_url}/v3/llm/providers'

        params = {
            'include': 'models',
            'type': 'chat'
        }

        response = requests.get(url, headers=self.headers, params=params)

        response.raise_for_status()

        return response.json()

    def chat(self, messages, tools=None, temperature=1, reasoning_effort='low', max_tokens=1000, stream=False):
        url = f'{self.base_url}/v1/chat/completions'

        formatted_messages = [
            self._format_message(message) for message in messages
        ]

        payload = {
            'model': self.model_name,
            'messages': formatted_messages,
            'stream': stream,
            'temperature': temperature,
            'reasoning_effort': reasoning_effort,
            'max_tokens': max_tokens,

        }

        if tools:
            payload['tools'] = [tool for tool in tools]

        response = requests.post(
            url,
            headers=self.headers,
            json=payload
        )

        if not response.ok:
            print('Status:', response.status_code)
            print('Response:', response.text)

        response.raise_for_status()

        data = response.json()

        choice = data['choices'][0]
        message = choice['message']

        tool_calls = [
            self._map_tool_call(tool_call) for tool_call in message.get('tool_calls', [])
        ]

        return ModelResponse(
            content=message.get('content'),
            tool_calls=tool_calls,
            finish_reason=choice.get('finish_reason')
        )
