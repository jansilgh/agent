import json
from pathlib import Path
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
    SERIALIZATION_VERSION = 1

    def __init__(
        self,
        system_prompt: str | None = None,
    ):
        self.messages: list[Message] = []

        if system_prompt:
            self.messages.append(SystemMessage(content=system_prompt))

    def add_system_message(
        self,
        text: str,
    ) -> None:
        self.messages.append(SystemMessage(content=text))

    def add_user_message(
        self, text: str | None = None, files: list[File] | None = None
    ) -> None:
        self.messages.append(UserMessage(text=text, files=files or []))

    def add_assistant_message(
        self,
        content: str | None,
        tool_calls: list[ToolCall] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.messages.append(
            AssistantMessage(
                content=content, tool_calls=tool_calls or [], metadata=metadata
            )
        )

    def add_tool_result(self, tool_call_id: str, tool_name: str, content: str) -> None:
        self.messages.append(
            ToolMessage(
                tool_call_id=tool_call_id,
                tool_name=tool_name,
                content=content,
            )
        )

    def get_messages(self) -> list[Message]:
        return self.messages.copy()

    def to_dict(self) -> dict[str, Any]:
        """Serialize the conversation into a JSON compatible dictionary."""

        data = {
            "version": self.SERIALIZATION_VERSION,
            "messages": [self._serialize_message(message) for message in self.messages],
        }

        normalized_data: dict[str, Any] = json.loads(json.dumps(data, allow_nan=False))

        return normalized_data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Conversation":
        """Reconstruct a conversation from its serialized representation."""

        if not isinstance(data, dict):
            raise ValueError("Conversation data must be a dictionary.")

        version = data.get("version")

        if version != cls.SERIALIZATION_VERSION or isinstance(version, bool):
            raise ValueError(
                f"Unsupported conversation serialization version: {version!r}"
            )

        messages = data.get("messages")

        if not isinstance(messages, list):
            raise ValueError("Conversation data must contain a messages list.")

        conversation = cls()

        for index, message_data in enumerate(messages):
            try:
                message = cls._deserialize_message(message_data)
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"Invalid message at index {index}: {exc}") from exc

            conversation.messages.append(message)

        return conversation

    @staticmethod
    def _serialize_message(message: Message) -> dict[str, Any]:

        if isinstance(message, SystemMessage):
            return {
                "role": "system",
                "content": message.content,
            }

        if isinstance(message, UserMessage):
            return {
                "role": "user",
                "text": message.text,
                "files": [{"path": str(file.path)} for file in (message.files or [])],
            }

        if isinstance(message, AssistantMessage):
            return {
                "role": "assistant",
                "content": message.content,
                "tool_calls": [
                    {
                        "id": tool_call.id,
                        "name": tool_call.name,
                        "arguments": tool_call.arguments,
                    }
                    for tool_call in message.tool_calls
                ],
                "metadata": message.metadata,
            }

        if isinstance(message, ToolMessage):
            return {
                "role": "tool",
                "tool_call_id": message.tool_call_id,
                "tool_name": message.tool_name,
                "content": message.content,
            }

        raise TypeError(f"Unsupported message type: {type(message).__name__}")

    @staticmethod
    def _deserialize_message(data: dict[str, Any]) -> Message:

        if not isinstance(data, dict):
            raise TypeError("Serialized message must be a dictionary.")

        role = data.get("role")

        if role == "system":
            return SystemMessage(
                content=data["content"],
            )

        if role == "user":
            return UserMessage(
                text=data.get("text"),
                files=[
                    File(path=Path(file_data["path"]))
                    for file_data in data.get("files", [])
                ],
            )

        if role == "assistant":
            return AssistantMessage(
                content=data.get("content"),
                tool_calls=[
                    ToolCall(
                        id=tool_call["id"],
                        name=tool_call["name"],
                        arguments=tool_call["arguments"],
                    )
                    for tool_call in data.get("tool_calls", [])
                ],
                metadata=data.get("metadata"),
            )

        if role == "tool":
            return ToolMessage(
                tool_call_id=data["tool_call_id"],
                tool_name=data["tool_name"],
                content=data["content"],
            )

        raise ValueError(f"Unknown message role: {role!r}")
