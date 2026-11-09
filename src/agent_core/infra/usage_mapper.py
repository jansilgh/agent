def as_token_count(value: object) -> int | None:
    """Normalize an untrusted provider token count."""
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value

    return None
