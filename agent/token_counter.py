from typing import Protocol

from domain.message import Message

class TokenCounter(Protocol):

    def count_message(
            self,
            message: Message
    ) -> int:
        ...