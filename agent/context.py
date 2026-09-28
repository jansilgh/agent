from agent.conversation import Conversation
from domain.message import Message

class ContextBuilder:
    def build(
            self,
            conversation: Conversation
    ) -> list[Message]:
        return conversation.get_messages()