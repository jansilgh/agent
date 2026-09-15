from domain.model import Model
from agent.conversation import Conversation

class MainAgent:
    def __init__(
            self,
            model: Model,
            tool_registry,
            system_prompt=None,
            max_steps=10
    ):
        self.model = model
        self.max_steps = max_steps
        self.tool_registry = tool_registry

        self.conversation = Conversation(
            system_prompt=system_prompt,
        )

    def run(self, text_content=None, files_content=None):
        self.conversation.add_user_message(
            text_content=text_content,
            files_content=files_content,
        )

        for step in range(self.max_steps):

            print(f"{'='*10} Agent step {step + 1} {'='*10}")

            response = self.model.chat(
                messages=self.conversation.get_messages(),
                tools=self.tool_registry.get_all()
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

                print(f'Executing tool {tool_call.name}')
                print(f'Arguments: {tool_call.arguments}')

                result = self.tool_registry.execute_tool_call(
                    tool_call
                )

                if result.successful:
                    tool_content = result.content
                    print(f'Result: {tool_content}')
                else:
                    tool_content = (
                        f'Tool execution failed: {result.error}'
                    )
                    print(f'Error: {result.error}')

                self.conversation.add_tool_result(
                    tool_call_id=tool_call.id,
                    content=tool_content,
                )
        raise RuntimeError(
                'Agent exceeded max allowed steps.'
        )
