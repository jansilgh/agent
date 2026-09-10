import os
import requests
from dotenv import load_dotenv
from domain.model_response import ModelResponse

load_dotenv()

class GlobAIClient:

    def __init__(self):
        self.base_url = os.environ['GLOBAI_BASE_URL']
        self.api_token = os.environ['GLOBAI_API_TOKEN']

        self.headers = {
            'Authorization': f'Bearer {self.api_token}',
            'Content-Type': 'application/json'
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

    def chat(self, model_name, messages, temperature=1, reasoning_effort='low', max_tokens=1000, stream=False, tools=None):
        url = f'{self.base_url}/v1/chat/completions'

        payload = {
            'model': model_name,
            'messages': messages,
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
