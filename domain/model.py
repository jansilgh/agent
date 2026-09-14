from typing import Protocol

from domain.message import Message
from domain.tool import Tool
from domain.model_response import ModelResponse

class Model(Protocol):

    def chat(
        self,
        messages: list[Message],
        tools: list[Tool] | None = None
    ) -> ModelResponse:
        ...