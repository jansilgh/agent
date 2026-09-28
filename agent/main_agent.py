from agent.conversation import Conversation
from agent.tool_registry import ToolRegistry
from agent.context import ContextBuilder
from domain.message import ToolCall
from domain.model import Model
from domain.file import File

class MainAgent:
    def __init__(
            self,
            model: Model,
            tool_registry: ToolRegistry,
            context_builder: ContextBuilder,
            max_steps=10
    ):
        self.model = model
        self.max_steps = max_steps
        self.tool_registry = tool_registry
        self.context_builder = context_builder

    def _execute_tool_calls(
            self,
            tool_calls: list[ToolCall],
            conversation: Conversation
    ):
        for tool_call in tool_calls:

            print(f'Executing tool {tool_call.name}')
            print(f'Arguments: {tool_call.arguments}')

            result = self.tool_registry.execute_tool_call(
                tool_call
            )

            if result.successful:
                tool_content = result.content
                print(f'Result: {tool_content}')
            else:
                tool_content = f'ERROR: {result.error}'
                print(f'Error: {result.error}')

            conversation.add_tool_result(
                tool_call_id=tool_call.id,
                tool_name=tool_call.name,
                content=tool_content,
            )

    def run(
            self,
            conversation: Conversation,
            text: str | None = None,
            files: list[File] | None = None
    ):

        conversation.add_user_message(
            text=text,
            files=files,
        )

        for step in range(self.max_steps):

            print(f"{'='*10} Agent step {step + 1} {'='*10}")

            context = self.context_builder.build(
                conversation
            )

            response = self.model.chat(
                messages=context,
                tools=self.tool_registry.get_all()
            )

            if not response.tool_calls:
                conversation.add_assistant_message(
                    response.content
                )

                return response.content

            conversation.add_assistant_message(
                response.content,
                response.tool_calls,
                response.metadata
            )

            self._execute_tool_calls(response.tool_calls, conversation)

        raise RuntimeError(
                'Agent exceeded max allowed steps.'
        )
