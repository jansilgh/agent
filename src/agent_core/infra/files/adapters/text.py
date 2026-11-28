import codecs

from agent_core.domain.attachment import AttachmentWarningCode
from agent_core.domain.content_part import TextPart
from agent_core.domain.file_handling import (
    AdapterInput,
    AdapterResult,
    AdapterWarning,
)
from agent_core.infra.files.envelope import truncate


class TextAdapter:
    """Convert text files into a normalized TextPart."""

    name = "text"

    def handle(self, request: AdapterInput) -> AdapterResult:
        text, fallback = decode_text(request.data)

        warnings: list[AdapterWarning] = []

        if fallback:
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.DECODE_FALLBACK,
                    message=f"Text decoded using fallback encoding: {fallback}.",
                )
            )

        text = text.replace("\r\n", "\n")

        text, was_truncated = truncate(
            text,
            request.limits.max_text_chars,
        )

        if was_truncated:
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.TRUNCATED,
                    message=(
                        "Text exceeded the maximum character limit "
                        f"of {request.limits.max_text_chars}."
                    ),
                )
            )

        return AdapterResult(
            parts=(TextPart(text=text),),
            warnings=tuple(warnings),
        )


def decode_text(data: bytes) -> tuple[str, str | None]:
    """Decode using BOM detection and progressively weaker encodings."""

    if data.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
        return data.decode("utf-32", errors="strict"), None

    if data.startswith((codecs.BOM_UTF8,)):
        return data.decode("utf-8-sig", errors="strict"), None

    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16", errors="strict"), None

    try:
        return data.decode("utf-8", errors="strict"), None
    except UnicodeDecodeError:
        pass

    try:
        return data.decode("cp1252", errors="strict"), "cp1252"
    except UnicodeDecodeError:
        pass

    return data.decode("latin-1", errors="strict"), "latin-1"
