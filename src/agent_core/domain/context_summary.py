from dataclasses import dataclass


@dataclass(frozen=True)
class ContextSummary:
    """Condensed form of the first `covered_messages` messages of a conversation."""

    text: str
    covered_messages: int

    def __post_init__(self) -> None:
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("Summary text must be a non-empty string.")

        if (
            isinstance(self.covered_messages, bool)
            or not isinstance(self.covered_messages, int)
            or self.covered_messages < 0
        ):
            raise ValueError("covered_messages must be a non-negative integer.")
