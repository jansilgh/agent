import json
from collections.abc import Callable

from agent_core.agent.attachment_tokens import AttachmentTokenEstimates
from agent_core.domain.content_part import (
    ContentPart,
    DocumentPart,
    ImagePart,
    TextPart,
)
from agent_core.domain.message import (
    AssistantMessage,
    Message,
    SystemMessage,
    ToolMessage,
    UserMessage,
)


class TextTokenCounter:
    """Builds a TokenCounter from a text tokenizer.

    count_text: returns the number of tokens in a string.
    tokens_per_message: cost added to every message (role markers, separators).
    tokens_per_attachment: fixed cost added to every attachment.

    Text attachment parts are counted using count_text.
    Native image and document parts use AttachmentTokenEstimates.

    Tool calls are counted as the tool name plus the JSON-encoded arguments.
    The count_text callable is not called for empty strings.
    """

    def __init__(
        self,
        count_text: Callable[[str], int],
        *,
        tokens_per_message: int = 0,
        tokens_per_attachment: int = 0,
        estimates: AttachmentTokenEstimates | None = None,
    ) -> None:
        if not callable(count_text):
            raise TypeError("count_text must be callable.")

        for name, value in (
            ("tokens_per_message", tokens_per_message),
            ("tokens_per_attachment", tokens_per_attachment),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer.")

        self._count_text = count_text
        self.tokens_per_message = tokens_per_message
        self.tokens_per_attachment = tokens_per_attachment

    def count_message(self, message: Message) -> int:
        total = self.tokens_per_message

        if isinstance(message, SystemMessage):
            total += self._count(message.content)

        elif isinstance(message, UserMessage):
            total += self._count(message.text or "")

            for attachment in message.attachments or []:
                total += self.tokens_per_attachment

                for part in attachment.parts:
                    total += self._count_part(part)

        elif isinstance(message, AssistantMessage):
            total += self._count(message.content or "")

            for tool_call in message.tool_calls:
                total += self._count(tool_call.name)
                total += self._count(
                    json.dumps(
                        tool_call.arguments,
                        ensure_ascii=False,
                        default=str,
                    )
                )

        elif isinstance(message, ToolMessage):
            total += self._count(message.content)

        else:
            raise TypeError(f"Unsupported message type: {type(message).__name__}")

        return total

    def _count_part(self, part: ContentPart) -> int:
        if isinstance(part, TextPart):
            return self._count(part.text)

        if isinstance(part, ImagePart):
            return AttachmentTokenEstimates().image(part)

        if isinstance(part, DocumentPart):
            return AttachmentTokenEstimates().document(part)

        raise TypeError(f"Unsupported content part: {type(part).__name__}")

    def _count(self, text: str) -> int:
        if not text:
            return 0

        value = self._count_text(text)

        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(
                f"count_text must return a non-negative integer, got {value!r}."
            )

        return value
