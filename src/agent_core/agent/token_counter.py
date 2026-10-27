from typing import Protocol

from agent_core.domain.message import Message


class TokenCounter(Protocol):

    def count_message(
            self,
            message: Message
    ) -> int:
        ...