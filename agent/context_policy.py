from dataclasses import dataclass

@dataclass(frozen=True)
class ContextPolicy:
    max_messages: int | None = None

    def __post_init__(self):
        if (
            self.max_messages is not None
            and self.max_messages <= 0
        ):
            raise ValueError(
                'max_messages must be None or positive.'
            )