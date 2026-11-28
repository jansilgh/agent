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


class ApproximateTokenCounter:
    """Estimates token usage using character counts and attachment metadata."""

    CHARS_PER_TOKEN = 4

    def count_message(self, message: Message) -> int:
        if isinstance(message, SystemMessage):
            return self._count_tokens_in_text(message.content)

        if isinstance(message, UserMessage):
            total = self._count_tokens_in_text(message.text or "")

            for attachment in message.attachments or []:
                for part in attachment.parts:
                    total += self._count_part(part)

            return total

        if isinstance(message, AssistantMessage):
            text = message.content or ""
            arguments = [tool_call.arguments for tool_call in message.tool_calls]

            return self._count_tokens_in_text(text) + sum(
                self._count_tokens_in_text(str(argument)) for argument in arguments
            )

        if isinstance(message, ToolMessage):
            return self._count_tokens_in_text(str(message.content))

        raise TypeError(f"Unsupported message type: {type(message).__name__}")

    def _count_part(self, part: ContentPart) -> int:
        if isinstance(part, TextPart):
            return self._count_tokens_in_text(part.text)

        if isinstance(part, ImagePart):
            return AttachmentTokenEstimates().image(part)

        if isinstance(part, DocumentPart):
            return AttachmentTokenEstimates().document(part)

        raise TypeError(f"Unsupported content part: {type(part).__name__}")

    def _count_tokens_in_text(self, text: str) -> int:
        if not text:
            return 0

        return max(
            1,
            (len(text) + self.CHARS_PER_TOKEN - 1) // self.CHARS_PER_TOKEN,
        )
