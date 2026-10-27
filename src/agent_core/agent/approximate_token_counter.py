from agent_core.domain.message import (
    AssistantMessage,
    Message,
    SystemMessage,
    ToolMessage,
    UserMessage,
)


class ApproximateTokenCounter:

    CHARS_PER_TOKEN = 4

    def count_message(
            self,
            message: Message
    ) -> int:

        if isinstance(message, SystemMessage):
            return self._count_tokens_in_text(
                message.content
            )

        if isinstance(message, UserMessage):
            text = message.text or ''
            return self._count_tokens_in_text(
                text
            )

        if isinstance(message, AssistantMessage):
            text = message.content or ''

            arguments = [
                tool_call.arguments
                for tool_call in message.tool_calls
            ]

            return self._count_tokens_in_text(text) + sum(
                self._count_tokens_in_text(
                    str(argument)
                )
                for argument in arguments
            )

        if isinstance(message, ToolMessage):
            return self._count_tokens_in_text(
                str(
                    message.content
                )
            )

        raise TypeError(
            f'Unsupported message type: '
            f'{type(message).__name__}'
        )

    def _count_tokens_in_text(
            self,
            text: str
    ) -> int:

        if not text:
            return 0

        return max(
            1,
            (len(text) + self.CHARS_PER_TOKEN - 1)
            // self.CHARS_PER_TOKEN,
        )