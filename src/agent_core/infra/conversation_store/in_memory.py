import json

from agent_core.agent.conversation import Conversation
from agent_core.infra.conversation_store.validation import validate_conversation_id


class InMemoryConversationStore:
    """Stores conversations in memory for the lifetime of the process."""

    def __init__(self):
        self._conversations: dict[str, str] = {}

    def save(self, conversation_id: str, conversation: Conversation) -> None:
        validate_conversation_id(conversation_id)

        self._conversations[conversation_id] = json.dumps(
            conversation.to_dict(),
            ensure_ascii=False,
            allow_nan=False,
        )

    def load(self, conversation_id: str) -> Conversation | None:
        validate_conversation_id(conversation_id)

        serialized = self._conversations.get(conversation_id)

        if serialized is None:
            return None

        data = json.loads(serialized)
        return Conversation.from_dict(data)

    def delete(self, conversation_id: str) -> None:
        validate_conversation_id(conversation_id)

        self._conversations.pop(conversation_id, None)
