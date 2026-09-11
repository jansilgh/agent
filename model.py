import os
import requests
from dotenv import load_dotenv

from domain.model_response import ModelResponse

load_dotenv()

class GlobAIClient:

    def __init__(self, llm_name):
        self.base_url = os.environ['GLOBAI_BASE_URL']
        self.api_token = os.environ['GLOBAI_API_TOKEN']
        self.llm_name = llm_name

        self.headers = {
            'Authorization': f'Bearer {self.api_token}',
            'Content-Type': 'application/json'
        }

    def _format_message(self, message):

        content = message.get('content')
        if not isinstance(content, dict):
            return message

        text_content = content.get('text')
        file_content = content.get('files')
        role = message.get('role')
        content = []

        if text_content:
            content.append(
                {
                    'type': 'text',
                    'text': text_content,
                }
            )

        if file_content:
            for file in file_content:
                content.append(
                    {
                        'type': 'image_url',
                        'image_url': file.to_data_url()
                    }
                )

        formatted_message = {
            'role': role,
            'content': content,
        }

        return formatted_message

    def obtain_chat_models(self):
        url = f'{self.base_url}/v3/llm/providers'

        params = {
            'include': 'models',
            'type': 'chat'
        }

        response = requests.get(url, headers=self.headers, params=params)

        response.raise_for_status()

        return response.json()

    def chat(self, messages, temperature=1, reasoning_effort='low', max_tokens=1000, stream=False, tools=None):
        url = f'{self.base_url}/v1/chat/completions'

        formatted_messages = [
            self._format_message(message) for message in messages
        ]

        payload = {
            'model': self.llm_name,
            'messages': formatted_messages,
            'stream': stream,
            'temperature': temperature,
            'reasoning_effort': reasoning_effort,
            'max_tokens': max_tokens,

        }

        if tools:
            payload['tools'] = tools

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

        return ModelResponse(
            content=message.get('content'),
            tool_calls=message.get('tool_calls', []),
            finish_reason=choice.get('finish_reason')
        )
