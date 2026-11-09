from typing import Protocol

from agent_core.agent.conversation import Conversation


class ConversationStore(Protocol):
    """Interface for storing and retrieving conversations."""

    def save(self, conversation_id: str, conversation: Conversation) -> None: ...

    def load(self, conversation_id: str) -> Conversation | None: ...

    def delete(self, conversation_id: str) -> None: ...
