import math
import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import replace

from agent_core.domain.document import Document

_TOKEN_PATTERN = re.compile(r"\w+")


def default_tokenize(text: str) -> list[str]:
    """Lowercase, strip accents and split into word tokens."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    stripped = "".join(char for char in decomposed if not unicodedata.combining(char))

    return _TOKEN_PATTERN.findall(stripped)


class BM25Retriever:
    """In-memory keyword retriever using Okapi BM25.

    Reference implementation of the Retriever protocol. By default it has no
    stemming, no stopword list and no synonyms. Accepts a custom `tokenizer`
    to change that.
    It is not safe to call `add()` while another thread is retrieving.
    """

    def __init__(
        self,
        documents: Iterable[Document] = (),
        *,
        k1: float = 1.5,
        b: float = 0.75,
        tokenizer: Callable[[str], list[str]] = default_tokenize,
    ):
        if not math.isfinite(k1) or k1 < 0:
            raise ValueError("k1 must be a non-negative finite number.")

        if not math.isfinite(b) or not 0 <= b <= 1:
            raise ValueError("b must be between 0 and 1.")

        self.k1 = k1
        self.b = b
        self.tokenizer = tokenizer

        self._documents: list[Document] = []
        self._ids: set[str] = set()
        self._lengths: list[int] = []
        self._total_length = 0
        self._postings: dict[str, dict[int, int]] = {}

        self.add(documents)

    def __len__(self) -> int:
        return len(self._documents)

    def add(self, documents: Iterable[Document]) -> None:
        """Index documents. Either all are added or on error none are."""
        new_documents = list(documents)

        seen = set(self._ids)

        for document in new_documents:
            if document.id in seen:
                raise ValueError(f"Duplicate document id: {document.id}")

            seen.add(document.id)

        prepared = [
            (document, self.tokenizer(document.text)) for document in new_documents
        ]

        for document, tokens in prepared:
            index = len(self._documents)

            self._documents.append(document)
            self._ids.add(document.id)
            self._lengths.append(len(tokens))
            self._total_length += len(tokens)

            for term, frequency in Counter(tokens).items():
                self._postings.setdefault(term, {})[index] = frequency

    def retrieve(self, query: str, k: int = 5) -> list[Document]:
        if isinstance(k, bool) or not isinstance(k, int) or k <= 0:
            raise ValueError("k must be a positive integer.")

        if not self._documents:
            return []

        document_count = len(self._documents)
        average_length = self._total_length / document_count or 1.0

        scores: defaultdict[int, float] = defaultdict(float)

        for term in dict.fromkeys(self.tokenizer(query)):
            postings = self._postings.get(term)

            if not postings:
                continue

            document_frequency = len(postings)
            idf = math.log(
                1
                + (document_count - document_frequency + 0.5)
                / (document_frequency + 0.5)
            )

            for index, frequency in postings.items():
                length_norm = self.k1 * (
                    1 - self.b + self.b * self._lengths[index] / average_length
                )
                scores[index] += (
                    idf * frequency * (self.k1 + 1) / (frequency + length_norm)
                )

        ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:k]

        return [replace(self._documents[index], score=score) for index, score in ranked]
