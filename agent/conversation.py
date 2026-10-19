from domain.file import File
from domain.message import (
    Message,
    SystemMessage,
    UserMessage,
    AssistantMessage,
    ToolMessage
)

class Conversation:
    def __init__(self, system_prompt=None):
        self.messages: list[Message] = []

        if system_prompt:
            self.messages.append(
                SystemMessage(
                    content=system_prompt
                )
            )

    def add_system_message(
            self,
            text: str,
    ) -> None:
        self.messages.append(
            SystemMessage(
                content=text
            )
        )

    def add_user_message(
            self,
            text: str | None = None,
            files: list[File] | None = None
    ):
        self.messages.append(
            UserMessage(
                text=text,
                files=files or []
            )
        )

    def add_assistant_message(
            self,
            content,
            tool_calls=None,
            metadata=None
    ):
        self.messages.append(
            AssistantMessage(
                content=content,
                tool_calls=tool_calls or [],
                metadata=metadata
            )
        )

    def add_tool_result(
            self,
            tool_call_id,
            tool_name,
            content
    ):
        self.messages.append(
            ToolMessage(
                tool_call_id=tool_call_id,
                tool_name=tool_name,
                content=content,
            )
        )

    def get_messages(self) -> list[Message]:
        return self.messages.copy()