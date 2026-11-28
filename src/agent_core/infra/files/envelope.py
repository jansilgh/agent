import html
import re

_TAG_PATTERN = re.compile(r"<(\s*/?\s*attached_file)", re.IGNORECASE)


def _neutralize(text: str) -> str:
    """Defuse attachment opening or closing tags."""

    return _TAG_PATTERN.sub(r"&lt;\1", text)


def wrap(attachment_id: str, name: str, media_type: str, body: str) -> str:
    """Wrap extracted text in a safe attachment envelope."""

    safe_name = html.escape(name, quote=True)
    safe_media_type = html.escape(media_type, quote=True)
    safe_body = _neutralize(body)

    return (
        f'<attached_file id="{attachment_id}" name="{safe_name}" '
        f'media_type="{safe_media_type}">\n{safe_body}\n</attached_file>'
    )


def label(attachment_id: str, name: str, media_type: str) -> str:
    """Create a label for a native attachment content part."""

    safe_name = html.escape(name, quote=True)
    safe_media_type = html.escape(media_type, quote=True)

    return (
        f'<attached_file id="{attachment_id}" name="{safe_name}" '
        f'media_type="{safe_media_type}" />'
    )


def placeholder(attachment_id: str, name: str, reason: str) -> str:
    """Represent an attachment that could not be processed."""

    safe_name = html.escape(name, quote=True)
    safe_reason = _neutralize(reason)

    return (
        f'<attached_file id="{attachment_id}" name="{safe_name}" '
        f'status="unprocessed">'
        f"Attachment could not be processed: {safe_reason}"
        f"</attached_file>"
    )


def truncate(text: str, limit: int) -> tuple[str, bool]:
    """Truncate text to a character limit and report whether it was truncated."""

    if not isinstance(text, str):
        raise TypeError("text must be a string.")

    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a non-negative integer.")

    if len(text) <= limit:
        return text, False

    remaining = len(text) - limit
    truncated = text[:limit] + f"\n[... truncated: {remaining} more characters]"

    return truncated, True
