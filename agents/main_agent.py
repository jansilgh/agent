import json

from conversation import Conversation

class MainAgent:
    def __init__(
            self,
            model,
            model_name,
            tool_registry,
            system_prompt=None,
    ):
        self.model = model
        self.model_name = model_name
        self.tool_registry = tool_registry

        self.conversation = Conversation(
            system_prompt=system_prompt,
        )

    def run(self, text_content=None, files_content=None):
        self.conversation.add_user_message(
            text_content=text_content,
            files_content=files_content
        )

        max_steps = 10

        for step in range(max_steps):

            print(f'{'=' * 10} Agent step {step + 1} {'=' * 10}')

            response = self.model.chat(
                model_name=self.model_name,
                messages=self.conversation.get_messages(),
                tools=self.tool_registry.definitions(),
            )

            if not response.tool_calls:
                self.conversation.add_assistant_message(
                    response.content
                )

                return response.content

            self.conversation.add_assistant_message(
                response.content,
                response.tool_calls,
            )

            for tool_call in response.tool_calls:

                function = tool_call['function']

                tool_name = function['name']

                arguments = json.loads(
                    function['arguments']
                )

                print(f'Executing tool {tool_name}')
                print(f'Arguments: {arguments}')

                try:
                    result = self.tool_registry.execute(
                        tool_name,
                        arguments
                    )
                except Exception as e:
                    result = f'Tool execution error: {e}'

                print(f'Result: {result}')

                self.conversation.add_tool_result(
                    tool_call_id=tool_call['id'],
                    content=result,
                )

        raise RuntimeError(
                'Agent exceeded max allowed steps.'
        )
