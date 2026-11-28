from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, fields
from typing import Protocol

from agent_core.domain.attachment import AttachmentWarningCode
from agent_core.domain.content_part import ContentPart


@dataclass(frozen=True)
class FileLimits:
    """Resource limits applied while processing attachments."""

    max_file_bytes: int = 20 * 1024 * 1024
    max_total_bytes: int = 50 * 1024 * 1024
    max_text_chars: int = 100_000
    max_total_text_chars: int = 200_000
    max_pdf_pages: int = 100
    max_image_side: int = 2048
    max_image_pixels: int = 50_000_000
    max_image_bytes: int = 5 * 1024 * 1024
    max_sheets: int = 10
    max_rows: int = 1_000
    max_columns: int = 50
    zip_max_entries: int = 10_000
    zip_max_uncompressed_bytes: int = 100 * 1024 * 1024
    zip_max_ratio: int = 100
    max_files_per_run: int = 20

    def __post_init__(self) -> None:
        for item in fields(self):
            value = getattr(self, item.name)

            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{item.name} must be a positive integer.")

        if self.max_file_bytes > self.max_total_bytes:
            raise ValueError("max_file_bytes must not exceed max_total_bytes.")

        if self.max_text_chars > self.max_total_text_chars:
            raise ValueError("max_text_chars must not exceed max_total_text_chars.")


@dataclass(frozen=True)
class AdapterInput:
    """Input supplied to a file adapter."""

    data: bytes
    name: str
    media_type: str
    sha256: str
    limits: FileLimits


@dataclass(frozen=True)
class AdapterWarning:
    """Processing warning returned by a file adapter."""

    code: AttachmentWarningCode
    message: str


@dataclass(frozen=True)
class AdapterResult:
    """Result returned by a file adapter. Parts represent the attachment body only."""

    parts: tuple[ContentPart, ...]
    warnings: tuple[AdapterWarning, ...] = ()


class AdapterRejected(Exception):
    """The adapter cannot or will not handle this file.

    message: curated, safe to show to the model and to log.
    code: warning code recorded for this rejection.
    notify: when False, the rejection is recorded only
    if the whole chain fails.
    """

    def __init__(
        self,
        message: str,
        *,
        code: AttachmentWarningCode = AttachmentWarningCode.ADAPTER_ERROR,
        notify: bool = True,
    ):
        super().__init__(message)
        self.code = code
        self.notify = notify


class AdapterUnavailable(AdapterRejected):
    """An optional dependency is missing. The message must include the install hint."""

    def __init__(self, message: str):
        super().__init__(message, code=AttachmentWarningCode.DEPENDENCY_MISSING)


class FileAdapter(Protocol):
    """Interface implemented by file processing adapters."""

    name: str

    def handle(self, request: AdapterInput) -> AdapterResult: ...


@dataclass(frozen=True, eq=False)
class FileHandlerConfig:
    """Configuration controlling attachment processing."""

    limits: FileLimits = field(default_factory=FileLimits)
    chains: Mapping[str, Sequence[FileAdapter]] = field(default_factory=dict)

    def chain_for(self, media_type: str) -> Sequence[FileAdapter]:
        """Return the adapter chain matching a detected media type.

        Resolution order:
        1. Exact media type.
        2. Wildcard media type.
        3. Empty tuple when no chain is configured.
        """

        if media_type in self.chains:
            return self.chains[media_type]

        major_type, separator, _ = media_type.partition("/")

        if separator:
            wildcard = f"{major_type}/*"

            if wildcard in self.chains:
                return self.chains[wildcard]

        return ()
