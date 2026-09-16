from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class Tool:
    name: str
    function: Callable
    description: str
    parameters: dict
    dependencies: dict[str, Any] = field(
        default_factory=dict
    )
    max_output_chars: int = 10**4