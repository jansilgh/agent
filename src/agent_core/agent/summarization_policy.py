from dataclasses import dataclass


@dataclass(frozen=True)
class SummarizationPolicy:
    """When and how older messages are condensed.

    trigger_tokens: summarize when the estimated context exceeds this.
        Keep it below the inner window's max_tokens, or the window will drop
        messages before they can be summarized.
    keep_recent_turns: user turns kept verbatim.
    max_summary_words: length target given to the summarizer.
    max_chars_per_message: per-message clip when rendering the transcript.
    max_chars_per_attachment: per-attachment text clip when rendering the transcript.
    """

    trigger_tokens: int
    keep_recent_turns: int = 2
    max_summary_words: int = 400
    max_chars_per_message: int = 2000
    max_chars_per_attachment: int = 1000

    def __post_init__(self) -> None:
        for name in (
            "trigger_tokens",
            "keep_recent_turns",
            "max_summary_words",
            "max_chars_per_message",
            "max_chars_per_attachment",
        ):
            value = getattr(self, name)

            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{name} must be a positive integer.")
