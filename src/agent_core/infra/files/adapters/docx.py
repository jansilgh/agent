import io
from collections import Counter
from typing import Any

from agent_core.domain.attachment import AttachmentWarningCode
from agent_core.domain.content_part import TextPart
from agent_core.domain.file_handling import (
    AdapterInput,
    AdapterRejected,
    AdapterResult,
    AdapterUnavailable,
    AdapterWarning,
)
from agent_core.infra.files.adapters.html import html_to_text
from agent_core.infra.files.zip_guard import check_zip, reject_xml_doctypes


def _mammoth() -> Any:
    try:
        import mammoth
    except ImportError as exc:
        raise AdapterUnavailable(
            "DOCX support is not installed (pip install 'agent-core[docx]')."
        ) from exc

    return mammoth


class DocxAdapter:
    """Extract text from DOCX attachments using Mammoth."""

    name = "docx"

    def handle(self, request: AdapterInput) -> AdapterResult:
        mammoth = _mammoth()
        limits = request.limits

        check_zip(request.data, limits)
        reject_xml_doctypes(request.data, limits)

        images_seen: list[int] = []

        def handle_image(image: object) -> dict[str, str]:
            images_seen.append(1)
            return {"alt": "image omitted"}

        try:
            result = mammoth.convert_to_html(
                io.BytesIO(request.data),
                convert_image=mammoth.images.img_element(handle_image),
            )
        except Exception as exc:
            raise AdapterRejected("the DOCX document is corrupt or unreadable") from exc

        extracted = html_to_text(
            result.value,
            limits.max_text_chars,
        )

        if not extracted.text:
            raise AdapterRejected("the document has no text")

        warnings: list[AdapterWarning] = []

        if images_seen:
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.IMAGES_OMITTED,
                    message=f"{len(images_seen)} images were omitted.",
                )
            )

        if result.messages:
            message_counts = Counter(message.type for message in result.messages)

            summary = ", ".join(
                f"{message_type}={count}"
                for message_type, count in sorted(message_counts.items())
            )

            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.PARTIAL_CONVERSION,
                    message=f"Mammoth reported conversion messages: {summary}.",
                )
            )

        if extracted.hidden_removed:
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.HIDDEN_CONTENT_REMOVED,
                    message=(
                        f"{extracted.hidden_removed} hidden elements were removed."
                    ),
                )
            )

        if extracted.truncated:
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.TRUNCATED,
                    message=(
                        "DOCX text exceeded the maximum character limit "
                        f"of {limits.max_text_chars}."
                    ),
                )
            )

        return AdapterResult(
            parts=(TextPart(extracted.text),),
            warnings=tuple(warnings),
        )
