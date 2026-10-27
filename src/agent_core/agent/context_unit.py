from dataclasses import dataclass

from agent_core.domain.message import (
    Message,
    SystemMessage,
)


@dataclass(frozen=True)
class ContextUnit:
    messages: tuple[Message, ...]

    @property
    def mandatory(self) -> bool:
        return any(
            isinstance(
                message,
                SystemMessage
            )
            for message in self.messages
        )