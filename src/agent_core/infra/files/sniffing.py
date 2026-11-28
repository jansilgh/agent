import codecs
import struct
import zipfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Literal

from agent_core.infra.files.media_types import TEXT_TYPES, canonical_media_type


@dataclass(frozen=True)
class Sniffed:
    """Media type detected from file contents or metadata."""

    media_type: str
    by: Literal["content", "declared", "extension", "fallback"]


_TEXT_EXTENSIONS = {
    ".md": "text/markdown",
    ".csv": "text/csv",
    ".tsv": "text/tab-separated-values",
    ".json": "application/json",
    ".xml": "application/xml",
    ".xsd": "application/xml",
    ".html": "text/html",
    ".htm": "text/html",
}

_DIB_HEADER_SIZES = frozenset({12, 40, 52, 56, 64, 108, 124})


def _decode_sample(sample: bytes) -> str | None:
    """Decode a possibly truncated sample. None means 'not text'."""

    if sample.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
        encoding = "utf-32"
    elif sample.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        encoding = "utf-16"
    elif b"\x00" in sample:
        return None
    else:
        encoding = "utf-8-sig"

    decoder = codecs.getincrementaldecoder(encoding)(errors="strict")

    try:
        return decoder.decode(sample, final=False)
    except UnicodeDecodeError:
        return None


def _is_text(data: bytes) -> bool:
    """Determine whether the initial bytes represent plausible text."""

    text = _decode_sample(data[:8192])

    if not text:
        return False

    control = sum(1 for ch in text if ord(ch) < 32 and ch not in "\t\n\f\r")

    return control / len(text) <= 0.01


def _detect_text(data: bytes) -> str:
    """Classify text by its content."""

    text = (_decode_sample(data[:8192]) or "").lstrip().lower()

    if text.startswith(("<!doctype html", "<html")):
        return "text/html"

    if text.startswith("<?xml"):
        return "application/xml"

    return "text/plain"


def _looks_like_bmp(data: bytes) -> bool:
    """Check the BMP signature and plausible DIB header size."""

    return (
        data.startswith(b"BM")
        and len(data) >= 18
        and struct.unpack_from("<I", data, 14)[0] in _DIB_HEADER_SIZES
    )


def _detect_binary(data: bytes) -> str | None:
    """Identify binary formats using their magic signatures."""

    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"

    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"

    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"

    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"

    if b"%PDF-" in data[:1024]:
        return "application/pdf"

    if _looks_like_bmp(data):
        return "image/bmp"

    if data.startswith((b"II*\x00", b"MM\x00*")):
        return "image/tiff"

    if (
        len(data) >= 12
        and data[4:8] == b"ftyp"
        and data[8:12] in {b"heic", b"heix", b"mif1", b"msf1"}
    ):
        return "image/heic"

    if data.startswith(b"PK\x03\x04"):
        return _detect_zip(data)

    return None


def _detect_zip(data: bytes) -> str:
    """Identify OOXML formats inside a valid ZIP container."""

    try:
        with zipfile.ZipFile(BytesIO(data)) as archive:
            names = set(archive.namelist())

    except (zipfile.BadZipFile, OSError):
        return "application/octet-stream"

    if "word/document.xml" in names:
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    if "xl/workbook.xml" in names:
        if "xl/vbaProject.bin" in names:
            return "application/vnd.ms-excel.sheet.macroEnabled.12"

        return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    if "ppt/presentation.xml" in names:
        return (
            "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        )

    return "application/zip"


def sniff(data: bytes, name: str, declared: str = "") -> Sniffed:
    """Determine a file's media type using its contents first.

    Detection order:
    1. Binary signatures.
    2. Valid ZIP containers and their internal filenames.
    3. Text content.
    4. Declared text media type.
    5. Text extension.
    6. Generic binary fallback.

    Binary signatures take precedence over declared types.
    """

    if not isinstance(data, bytes):
        raise TypeError("data must be bytes.")

    if not isinstance(name, str):
        raise TypeError("name must be a string.")

    if not isinstance(declared, str):
        raise TypeError("declared must be a string.")

    if not data:
        return Sniffed(
            media_type="application/octet-stream",
            by="fallback",
        )

    binary_type = _detect_binary(data)

    if binary_type is not None:
        return Sniffed(
            media_type=binary_type,
            by="content",
        )

    if _is_text(data):
        content_type = _detect_text(data)

        if content_type != "text/plain":
            return Sniffed(
                media_type=content_type,
                by="content",
            )

        declared_type = canonical_media_type(declared)

        if declared_type in TEXT_TYPES and declared_type != "text/plain":
            return Sniffed(
                media_type=declared_type,
                by="declared",
            )

        extension_type = _TEXT_EXTENSIONS.get(Path(name).suffix.lower())

        if extension_type is not None:
            return Sniffed(
                media_type=extension_type,
                by="extension",
            )

        return Sniffed(
            media_type="text/plain",
            by="content",
        )

    return Sniffed(
        media_type="application/octet-stream",
        by="fallback",
    )
