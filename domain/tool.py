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