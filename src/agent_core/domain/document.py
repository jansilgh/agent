import math
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Document:
    """A text that can be retrieved.

    id: identifier, unique within a retriever (for example a file path plus
        chunk number). The model cites it, so it must be readable.
    text: the content.
    metadata: free-form and JSON-serializable data (source, title, page...).
        It is shown to the model by the retrieval tool, so it should be small.
    score: relevance assigned by the retriever for one query. Higher is more
        relevant; the scale is retriever-specific. None when not applicable.
    """

    id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)
    score: float | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError("Document id must be a non-empty string.")

        if not isinstance(self.text, str):
            raise ValueError("Document text must be a string.")

        if self.score is not None and (
            isinstance(self.score, bool)
            or not isinstance(self.score, (int, float))
            or not math.isfinite(self.score)
        ):
            raise ValueError("Document score must be a finite number or None.")
