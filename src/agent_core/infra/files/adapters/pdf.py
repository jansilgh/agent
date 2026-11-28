import io

from agent_core.domain.attachment import AttachmentWarningCode
from agent_core.domain.content_part import DocumentPart, TextPart
from agent_core.domain.file_handling import (
    AdapterInput,
    AdapterRejected,
    AdapterResult,
    AdapterUnavailable,
    AdapterWarning,
)
from agent_core.infra.files.envelope import truncate

_MIN_TOTAL_CHARS = 16


def _pypdf():
    try:
        import pypdf
    except ImportError as exc:
        raise AdapterUnavailable(
            "PDF support is not installed (pip install 'agent-core[pdf]')."
        ) from exc

    return pypdf


def _compact_ranges(pages: list[int]) -> str:
    """Convert page numbers into compact ranges.

    Example:
        [3, 4, 5, 9] -> "3-5, 9"
    """
    if not pages:
        return ""

    ranges: list[str] = []
    start = previous = pages[0]

    for page in pages[1:]:
        if page == previous + 1:
            previous = page
            continue

        if start == previous:
            ranges.append(str(start))
        else:
            ranges.append(f"{start}-{previous}")

        start = previous = page

    if start == previous:
        ranges.append(str(start))
    else:
        ranges.append(f"{start}-{previous}")

    return ", ".join(ranges)


class PdfTextAdapter:
    """Extract text from PDF attachments using pypdf."""

    name = "pdf_text"

    def handle(self, request: AdapterInput) -> AdapterResult:
        pypdf = _pypdf()
        limits = request.limits

        try:
            reader = pypdf.PdfReader(
                io.BytesIO(request.data),
                strict=False,
            )

            if reader.is_encrypted:
                raise AdapterRejected("the PDF is encrypted")

            total_pages = len(reader.pages)
            page_limit = min(total_pages, limits.max_pdf_pages)

            chunks: list[str] = []
            empty_pages: list[int] = []
            used = 0
            truncated = False

            for index in range(page_limit):
                text = (reader.pages[index].extract_text() or "").strip()

                if not text:
                    empty_pages.append(index + 1)
                    chunks.append(f"[page {index + 1}: no extractable text]")
                    continue

                chunks.append(f"[page {index + 1}]\n{text}")
                used += len(text)

                if used >= limits.max_text_chars:
                    truncated = True
                    break

        except AdapterRejected:
            raise

        except pypdf.errors.PyPdfError as exc:
            raise AdapterRejected("the PDF is corrupt or unreadable") from exc

        if used < _MIN_TOTAL_CHARS:
            raise AdapterRejected(
                "the PDF has no text layer.",
                code=AttachmentWarningCode.NO_TEXT_LAYER,
            )

        body, cut = truncate(
            "\n\n".join(chunks),
            limits.max_text_chars,
        )

        warnings: list[AdapterWarning] = []

        if truncated or cut:
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.TRUNCATED,
                    message=(
                        f"PDF text exceeded the maximum character limit "
                        f"of {limits.max_text_chars}."
                    ),
                )
            )

        if empty_pages:
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.NO_TEXT_LAYER,
                    message=(
                        "Pages without extractable text: "
                        f"{_compact_ranges(empty_pages)}."
                    ),
                )
            )

        if total_pages > limits.max_pdf_pages:
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.PAGE_LIMIT,
                    message=(
                        f"Processed the first {limits.max_pdf_pages} "
                        f"of {total_pages} PDF pages."
                    ),
                )
            )

        return AdapterResult(
            parts=(TextPart(body),),
            warnings=tuple(warnings),
        )


class PdfNativeAdapter:
    """Validate PDF attachments and preserve them as native document parts."""

    name = "pdf_native"

    def handle(self, request: AdapterInput) -> AdapterResult:
        if b"%PDF-" not in request.data[:1024]:
            raise AdapterRejected("the file does not have a valid PDF signature")

        pypdf = _pypdf()

        try:
            reader = pypdf.PdfReader(
                io.BytesIO(request.data),
                strict=False,
            )

            if reader.is_encrypted:
                raise AdapterRejected("the PDF is encrypted")

            total_pages = len(reader.pages)

            if total_pages > request.limits.max_pdf_pages:
                raise AdapterRejected(
                    (
                        f"PDF exceeds the maximum page limit of "
                        f"{request.limits.max_pdf_pages} pages."
                    ),
                    code=AttachmentWarningCode.PAGE_LIMIT,
                )

        except AdapterRejected:
            raise

        except pypdf.errors.PyPdfError as exc:
            raise AdapterRejected("the PDF is corrupt or unreadable") from exc

        return AdapterResult(
            parts=(
                DocumentPart(
                    data=request.data,
                    media_type="application/pdf",
                    name=request.name,
                    pages=total_pages,
                ),
            )
        )
