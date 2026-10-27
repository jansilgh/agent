from typing import Protocol

from agent_core.domain.message import Message
from agent_core.domain.model_response import ModelResponse
from agent_core.domain.tool import Tool


class Model(Protocol):

    def chat(
        self,
        messages: list[Message],
        tools: list[Tool] | None = None
    ) -> ModelResponse:
        ...