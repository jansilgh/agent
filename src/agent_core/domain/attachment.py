import re
from dataclasses import dataclass
from enum import StrEnum

from agent_core.domain.content_part import (
    ContentPart,
    DocumentPart,
    ImagePart,
    TextPart,
)

_ATTACHMENT_ID_PATTERN = re.compile(r"att_[0-9a-f]{12}")


class AttachmentWarningCode(StrEnum):
    TOO_LARGE = "too_large"
    BUDGET_EXCEEDED = "budget_exceeded"
    UNSUPPORTED_TYPE = "unsupported_type"
    MEDIA_TYPE_MISMATCH = "media_type_mismatch"
    ADAPTER_ERROR = "adapter_error"
    DEPENDENCY_MISSING = "dependency_missing"
    TRUNCATED = "truncated"
    NO_TEXT_LAYER = "no_text_layer"
    PAGE_LIMIT = "page_limit"
    DOWNSCALED = "downscaled"
    REENCODED = "reencoded"
    ANIMATED_IMAGE = "animated_image"
    DECODE_FALLBACK = "decode_fallback"
    HIDDEN_CONTENT_REMOVED = "hidden_content_removed"
    IMAGES_OMITTED = "images_omitted"
    PARTIAL_CONVERSION = "partial_conversion"
    FORMULA_NOT_CACHED = "formula_not_cached"
    SHEET_LIMIT = "sheet_limit"
    READ_ERROR = "read_error"


@dataclass(frozen=True)
class AttachmentWarning:
    code: AttachmentWarningCode
    message: str
    attachment: str

    def __post_init__(self) -> None:
        if not isinstance(self.code, AttachmentWarningCode):
            raise TypeError("code must be an AttachmentWarningCode.")

        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("message must be a nonempty string.")

        if not isinstance(self.attachment, str) or not self.attachment.strip():
            raise ValueError("attachment must be a nonempty string.")


@dataclass(frozen=True)
class Attachment:
    id: str
    name: str
    media_type: str
    declared_media_type: str
    size_bytes: int
    sha256: str | None
    parts: tuple[ContentPart, ...]
    adapter: str | None
    warnings: tuple[AttachmentWarning, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not _ATTACHMENT_ID_PATTERN.fullmatch(
            self.id
        ):
            raise ValueError("id must have the form 'att_' followed by 12 hex digits.")

        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must be a nonempty string.")

        if not isinstance(self.media_type, str) or not self.media_type.strip():
            raise ValueError("media_type must be a nonempty string.")

        if not isinstance(self.declared_media_type, str):
            raise TypeError("declared_media_type must be a string.")

        if (
            isinstance(self.size_bytes, bool)
            or not isinstance(self.size_bytes, int)
            or self.size_bytes < 0
        ):
            raise ValueError("size_bytes must be a nonnegative integer.")

        if self.sha256 is not None and (
            not isinstance(self.sha256, str)
            or not re.fullmatch(r"[0-9a-f]{64}", self.sha256)
        ):
            raise ValueError(
                "sha256 must be a 64 character lowercase hex digest or None."
            )

        if not isinstance(self.parts, tuple):
            raise TypeError("parts must be a tuple.")

        if not all(
            isinstance(part, (TextPart, ImagePart, DocumentPart)) for part in self.parts
        ):
            raise TypeError("parts must contain only ContentPart instances.")

        if self.adapter is not None and (
            not isinstance(self.adapter, str) or not self.adapter.strip()
        ):
            raise ValueError("adapter must be a nonempty string or None.")

        if not isinstance(self.warnings, tuple):
            raise TypeError("warnings must be a tuple.")

        if not all(isinstance(warning, AttachmentWarning) for warning in self.warnings):
            raise TypeError("warnings must contain only AttachmentWarning instances.")
