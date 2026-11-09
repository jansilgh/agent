from dataclasses import dataclass
from typing import Protocol

from agent_core.agent.conversation import Conversation
from agent_core.domain.context_summary import ContextSummary
from agent_core.domain.message import Message
from agent_core.domain.usage import Usage


@dataclass(frozen=True)
class ContextResult:
    """Messages to send to the model and information about how they were built.

    usage: model usage spent building the context.
    summary: a summary checkpoint the caller should persist on the conversation.
    """

    messages: list[Message]
    usage: Usage | None = None
    summary: ContextSummary | None = None


class ContextStrategy(Protocol):
    """Decides which messages from a conversation are sent to the model."""

    def build(
        self,
        conversation: Conversation,
        system_instruction: str | None = None,
    ) -> ContextResult: ...
