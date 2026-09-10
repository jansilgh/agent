from domain.file import File

class Conversation:
    def __init__(self, system_prompt=None):
        self.messages = []

        if system_prompt:
            self.messages.append(
                {
                    'role': 'system',
                    'content': system_prompt
                }
            )

    def add_user_message(self, text_content=None, files_content=None):
        content = []

        if text_content:
            content.append(
                {
                    'type': 'text',
                    'text': text_content,
                }
            )

        if files_content:
            for file in files_content:
                content.append(
                    {
                        'type': 'image_url',
                        'image_url': file.to_data_url()
                    }
                )

        self.messages.append(
            {
                'role': 'user',
                'content': content
            }
        )

    def add_assistant_message(self, content, tool_calls=None):
        message = {
            'role': 'assistant',
            'content': content
        }

        if tool_calls:
            message['tool_calls'] = tool_calls

        self.messages.append(message)

    def add_tool_result(self, tool_call_id, content):
        self.messages.append(
            {
                'role': 'tool',
                'tool_call_id': tool_call_id,
                'content': content,
            }
        )

    def get_messages(self):
        return self.messages