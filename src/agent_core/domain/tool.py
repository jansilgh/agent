from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Tool:
    name: str
    function: Callable[..., Any]
    description: str
    parameters_schema: dict[str, Any]
    dependencies: dict[str, Any] = field(
        default_factory=dict
    )
    max_output_chars: int = 10**4