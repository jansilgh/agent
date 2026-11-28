_ALIASES = {
    "text/xml": "application/xml",
    "text/json": "application/json",
    "application/x-json": "application/json",
}

TEXT_TYPES = frozenset(
    {
        "text/plain",
        "text/markdown",
        "text/csv",
        "text/tab-separated-values",
        "text/html",
        "application/json",
        "application/xml",
    }
)

_TEXT_LIKE_EXACT = frozenset({"application/json", "application/xml"})


def canonical_media_type(value: str) -> str:
    """Lowercase, drop parameters, map common aliases."""
    base = value.split(";", 1)[0].strip().lower()
    return _ALIASES.get(base, base)


def is_text_like(media_type: str) -> bool:
    return media_type.startswith("text/") or media_type in _TEXT_LIKE_EXACT


def is_media_type_mismatch(declared: str, detected: str) -> bool:
    """True only for mismatches worth telling the model's operator about.

    Silent: no declared type, octet-stream on either side,
    and any difference inside the text family, eg text/xml vs
    application/xml.
    """
    if not declared:
        return False

    declared_type = canonical_media_type(declared)
    detected_type = canonical_media_type(detected)

    if declared_type == detected_type:
        return False

    if "application/octet-stream" in (declared_type, detected_type):
        return False

    return not (is_text_like(declared_type) and is_text_like(detected_type))
