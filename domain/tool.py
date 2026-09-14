from dataclasses import dataclass
from typing import Callable

@dataclass
class Tool:
    name: str
    function: Callable
    description: str
    parameters: dict