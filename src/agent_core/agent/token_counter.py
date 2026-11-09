from typing import Protocol

from agent_core.domain.message import Message


class TokenCounter(Protocol):
    """Estimates how many context tokens a single message consumes.

    Context strategies use it to enforce token budgets.
    """

    def count_message(self, message: Message) -> int: ...
