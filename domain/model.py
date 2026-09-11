from typing import Protocol

from domain.model_response import ModelResponse

class Model(Protocol):

    def chat(
        self,
        messages: list,
        tools: list | None = None
    ) -> ModelResponse:
        ...