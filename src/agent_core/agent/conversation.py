import base64
import json
from typing import Any

from agent_core.domain.attachment import (
    Attachment,
    AttachmentWarning,
    AttachmentWarningCode,
)
from agent_core.domain.content_part import (
    ContentPart,
    DocumentPart,
    ImagePart,
    TextPart,
)
from agent_core.domain.context_summary import ContextSummary
from agent_core.domain.message import (
    AssistantMessage,
    Message,
    SystemMessage,
    ToolMessage,
    UserMessage,
)
from agent_core.domain.tool_call import ToolCall


def _json_safe(value: Any) -> Any:
    """Normalize free form values (metadata, tool arguments) to JSON types."""
    return json.loads(json.dumps(value, allow_nan=False))


class Conversation:
    SERIALIZATION_VERSION = 3

    def __init__(
        self,
        system_prompt: str | None = None,
    ):
        self.messages: list[Message] = []
        self.summary: ContextSummary | None = None

        if system_prompt:
            self.messages.append(SystemMessage(content=system_prompt))

    def add_system_message(
        self,
        text: str,
    ) -> None:
        self.messages.append(SystemMessage(content=text))

    def add_user_message(
        self, text: str | None = None, attachments: list[Attachment] | None = None
    ) -> None:
        self.messages.append(UserMessage(text=text, attachments=attachments or []))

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
        return {
            "version": self.SERIALIZATION_VERSION,
            "messages": [self._serialize_message(m) for m in self.messages],
            "summary": None
            if self.summary is None
            else {
                "text": self.summary.text,
                "covered_messages": self.summary.covered_messages,
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Conversation":
        """Reconstruct a conversation from its serialized representation."""

        if not isinstance(data, dict):
            raise ValueError("Conversation data must be a dictionary.")

        version = data.get("version")

        if isinstance(version, bool) or version != cls.SERIALIZATION_VERSION:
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

        summary_data = data.get("summary")

        if summary_data is not None:
            conversation.summary = cls._deserialize_summary(
                summary_data, message_count=len(conversation.messages)
            )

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
                "attachments": [
                    Conversation._serialize_attachment(a)
                    for a in (message.attachments or [])
                ],
            }

        if isinstance(message, AssistantMessage):
            return {
                "role": "assistant",
                "content": message.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "name": tc.name,
                        "arguments": _json_safe(tc.arguments),
                    }
                    for tc in message.tool_calls
                ],
                "metadata": _json_safe(message.metadata),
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
            raw = data.get("attachments", [])
            if not isinstance(raw, list):
                raise TypeError("attachments must be a list.")
            return UserMessage(
                text=data.get("text"),
                attachments=[Conversation._deserialize_attachment(a) for a in raw],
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

    @staticmethod
    def _deserialize_summary(data: Any, message_count: int) -> ContextSummary:
        if not isinstance(data, dict):
            raise ValueError("Conversation summary must be a dictionary.")

        try:
            summary = ContextSummary(
                text=data["text"],
                covered_messages=data["covered_messages"],
            )
        except (KeyError, TypeError) as exc:
            raise ValueError(f"Invalid conversation summary: {exc}") from exc

        if summary.covered_messages > message_count:
            raise ValueError(
                "Conversation summary covers more messages than the conversation has."
            )

        return summary

    @staticmethod
    def _serialize_attachment(attachment: Attachment) -> dict[str, Any]:
        return {
            "id": attachment.id,
            "name": attachment.name,
            "media_type": attachment.media_type,
            "declared_media_type": attachment.declared_media_type,
            "size_bytes": attachment.size_bytes,
            "sha256": attachment.sha256,
            "adapter": attachment.adapter,
            "warnings": [
                {"code": w.code.value, "message": w.message}
                for w in attachment.warnings
            ],
            "parts": [Conversation._serialize_part(p) for p in attachment.parts],
        }

    @staticmethod
    def _serialize_part(part: ContentPart) -> dict[str, Any]:
        if isinstance(part, TextPart):
            return {"type": "text", "text": part.text}
        if isinstance(part, ImagePart):
            return {
                "type": "image",
                "media_type": part.media_type,
                "width": part.width,
                "height": part.height,
                "data_base64": base64.b64encode(part.data).decode("ascii"),
            }
        if isinstance(part, DocumentPart):
            return {
                "type": "document",
                "media_type": part.media_type,
                "name": part.name,
                "pages": part.pages,
                "data_base64": base64.b64encode(part.data).decode("ascii"),
            }
        raise TypeError(f"Unsupported content part: {type(part).__name__}")

    @staticmethod
    def _deserialize_attachment(data: Any) -> Attachment:
        if not isinstance(data, dict):
            raise TypeError("Serialized attachment must be a dictionary.")
        name = data["name"]
        return Attachment(
            id=data["id"],
            name=name,
            media_type=data["media_type"],
            declared_media_type=data["declared_media_type"],
            size_bytes=data["size_bytes"],
            sha256=data["sha256"],
            parts=tuple(Conversation._deserialize_part(p) for p in data["parts"]),
            adapter=data["adapter"],
            warnings=tuple(
                AttachmentWarning(
                    code=AttachmentWarningCode(w["code"]),
                    message=w["message"],
                    attachment=name,
                )
                for w in data["warnings"]
            ),
        )

    @staticmethod
    def _deserialize_part(data: Any) -> ContentPart:
        if not isinstance(data, dict):
            raise TypeError("Serialized part must be a dictionary.")
        kind = data.get("type")
        if kind == "text":
            return TextPart(text=data["text"])
        if kind == "image":
            return ImagePart(
                data=Conversation._decode_base64(data["data_base64"]),
                media_type=data["media_type"],
                width=data.get("width"),
                height=data.get("height"),
            )
        if kind == "document":
            return DocumentPart(
                data=Conversation._decode_base64(data["data_base64"]),
                media_type=data["media_type"],
                name=data["name"],
                pages=data.get("pages"),
            )
        raise ValueError(f"Unknown part type: {kind!r}")

    @staticmethod
    def _decode_base64(value: Any) -> bytes:
        if not isinstance(value, str):
            raise TypeError("data_base64 must be a string.")
        return base64.b64decode(value, validate=True)
