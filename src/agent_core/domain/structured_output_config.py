from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class StructuredOutputConfig:
    schema: dict[str, Any]
    name: str = "structured_output"
    description: str = "Return a response matching the required JSON schema."
