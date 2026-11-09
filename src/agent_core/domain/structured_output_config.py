import re
from dataclasses import dataclass
from typing import Any

_NAME_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")


@dataclass(frozen=True)
class StructuredOutputConfig:
    """Describes the JSON the model must return.

    max_repair_attempts: how many times the agent may send the validation error
        back to the model and retry. 0 disables the repair loop.
    name: also used as the schema name for providers that require one
        (OpenAI-style response_format), so it is restricted to a safe subset.
    """

    schema: dict[str, Any]
    name: str = "structured_output"
    description: str = "Return a response matching the required JSON schema."
    max_repair_attempts: int = 2

    def __post_init__(self) -> None:
        if (
            isinstance(self.max_repair_attempts, bool)
            or not isinstance(self.max_repair_attempts, int)
            or self.max_repair_attempts < 0
        ):
            raise ValueError("max_repair_attempts must be a non-negative integer.")

        if not _NAME_PATTERN.fullmatch(self.name):
            raise ValueError(
                "name must be 1-64 characters: letters, digits, hyphens, underscores."
            )
