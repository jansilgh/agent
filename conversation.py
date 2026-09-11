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
        self.messages.append(
            {
                'role': 'user',
                'content': {
                    'text': text_content,
                    'files': files_content or [],
                }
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