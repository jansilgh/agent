from dataclasses import dataclass


@dataclass
class ModelConfig:
    model_name: str
    temperature: float = 1
    reasoning_effort: str = "low"
    max_tokens: int = 8192
    stream: bool = False
    timeout: int = 60
    max_attempts: int = 5
    native_structured_output: bool = False

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be positive.")
