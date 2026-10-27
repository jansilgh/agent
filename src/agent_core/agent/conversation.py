from typing import Any

from agent_core.domain.file import File
from agent_core.domain.message import (
    AssistantMessage,
    Message,
    SystemMessage,
    ToolMessage,
    UserMessage,
)
from agent_core.domain.tool_call import ToolCall


class Conversation:
    def __init__(
            self,
            system_prompt: str | None = None,
    ):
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
    ) -> None:
        self.messages.append(
            UserMessage(
                text=text,
                files=files or []
            )
        )

    def add_assistant_message(
            self,
            content: str | None,
            tool_calls: list[ToolCall] | None = None,
            metadata: dict[str, Any] | None = None
    ) -> None:
        self.messages.append(
            AssistantMessage(
                content=content,
                tool_calls=tool_calls or [],
                metadata=metadata
            )
        )

    def add_tool_result(
            self,
            tool_call_id: str,
            tool_name: str,
            content: str
    ) -> None:
        self.messages.append(
            ToolMessage(
                tool_call_id=tool_call_id,
                tool_name=tool_name,
                content=content,
            )
        )

    def get_messages(self) -> list[Message]:
        return self.messages.copy()