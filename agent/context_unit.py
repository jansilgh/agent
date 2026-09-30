from dataclasses import dataclass

from domain.message import Message

@dataclass(frozen=True)
class ContextUnit:
    messages: tuple[Message, ...]