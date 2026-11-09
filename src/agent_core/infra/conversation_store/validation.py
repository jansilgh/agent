import re

_CONVERSATION_ID_PATTERN = re.compile(r"[a-z0-9_-]+")


def validate_conversation_id(conversation_id: str) -> None:
    if not isinstance(conversation_id, str) or not conversation_id:
        raise ValueError("Conversation ID must be a non-empty string.")

    if not _CONVERSATION_ID_PATTERN.fullmatch(conversation_id):
        raise ValueError(
            "Conversation ID can only contain lowercase ASCII letters, "
            "numbers, hyphens and underscores."
        )
