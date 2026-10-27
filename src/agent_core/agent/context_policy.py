from dataclasses import dataclass


@dataclass(frozen=True)
class ContextPolicy:
    max_messages: int | None = None
    max_tokens: int | None = None

    def __post_init__(self):
        if (
            self.max_messages is not None
            and self.max_messages <= 0
        ):
            raise ValueError(
                'max_messages must be None or positive.'
            )

        if (
            self.max_tokens is not None
            and self.max_tokens <= 0
        ):
            raise ValueError(
                'max_tokens must be None or positive.'
            )