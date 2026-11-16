import math
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Tool:
    name: str
    function: Callable[..., Any]
    description: str
    parameters_schema: dict[str, Any]
    dependencies: dict[str, Any] = field(default_factory=dict)
    max_output_chars: int = 10**4
    timeout_seconds: float = 30.0
    requires_approval: bool = False

    def __post_init__(self) -> None:
        if (
            isinstance(self.timeout_seconds, bool)
            or not isinstance(self.timeout_seconds, (int, float))
            or not math.isfinite(self.timeout_seconds)
            or self.timeout_seconds <= 0
        ):
            raise ValueError("timeout_seconds must be positive.")

        if not isinstance(self.requires_approval, bool):
            raise ValueError("requires_approval must be a bool.")
