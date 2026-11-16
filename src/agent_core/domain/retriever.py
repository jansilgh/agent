from typing import Protocol

from agent_core.domain.document import Document


class Retriever(Protocol):
    """Finds the documents most relevant to a query.

    Contract for implementations:
    - Return at most `k` documents, most relevant first.
    - Return an empty list when nothing matches.
    - Return copies with `score` set when a meaningful score exists.
    - Raise on operational failure. When used through a tool, the registry
      reports the exception as an execution error to the model.
    """

    def retrieve(self, query: str, k: int) -> list[Document]: ...
