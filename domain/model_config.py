from dataclasses import dataclass

@dataclass
class ModelConfig:
    model_name: str
    temperature: float = 1
    reasoning_effort: str = 'low'
    max_tokens: int = 1000
    stream: bool = False
    timeout: int = 60