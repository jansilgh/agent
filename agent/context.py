from agent.conversation import Conversation
from agent.context_policy import ContextPolicy
from domain.message import (
    SystemMessage,
    Message
)

class ContextBuilder:
    def __init__(
            self,
            policy: ContextPolicy | None = None
    ):
        self.policy = policy or ContextPolicy()

    def build(
            self,
            conversation: Conversation
    ) -> list[Message]:

        messages = conversation.get_messages()

        if self.policy.max_messages is None:
            return messages

        system_messages = [
            message for message in messages
            if isinstance(message, SystemMessage)
        ]

        non_system_messages = [
            message for message in messages
            if not isinstance(message, SystemMessage)
        ]

        remaining_indexes = (
            self.policy.max_messages - len(system_messages)
        )

        if remaining_indexes <= 0:
            return system_messages

        return (
                system_messages
                + non_system_messages[-remaining_indexes:]
        )