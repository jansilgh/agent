from collections.abc import Mapping, Sequence

from agent_core.domain.file_handling import FileAdapter, FileHandlerConfig, FileLimits
from agent_core.infra.files.adapters.docx import DocxAdapter
from agent_core.infra.files.adapters.html import HtmlAdapter
from agent_core.infra.files.adapters.image import (
    ImagePassthroughAdapter,
    ImageReencodeAdapter,
)
from agent_core.infra.files.adapters.pdf import PdfNativeAdapter, PdfTextAdapter
from agent_core.infra.files.adapters.text import TextAdapter
from agent_core.infra.files.adapters.xlsx import XlsxAdapter


def default_file_handler_config(
    *,
    native_pdf: bool = False,
    strip_image_metadata: bool = False,
    limits: FileLimits | None = None,
) -> FileHandlerConfig:
    text = TextAdapter()
    passthrough = ImagePassthroughAdapter()
    reencode = ImageReencodeAdapter()
    png_jpeg_webp: list[FileAdapter] = (
        [reencode] if strip_image_metadata else [passthrough, reencode]
    )
    pdf_text = PdfTextAdapter()
    pdf_native = PdfNativeAdapter()
    html = HtmlAdapter()
    docx = DocxAdapter()
    xlsx = XlsxAdapter()

    chains: Mapping[str, Sequence[FileAdapter]] = {
        "text/plain": [text],
        "text/markdown": [text],
        "text/csv": [text],
        "text/tab-separated-values": [text],
        "application/json": [text],
        "application/xml": [text],
        "image/png": png_jpeg_webp,
        "image/jpeg": png_jpeg_webp,
        "image/webp": png_jpeg_webp,
        "image/gif": [reencode],
        "image/bmp": [reencode],
        "image/tiff": [reencode],
        "application/pdf": ([pdf_native, pdf_text] if native_pdf else [pdf_text]),
        "text/html": [html],
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [
            docx
        ],
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [xlsx],
        "application/vnd.ms-excel.sheet.macroEnabled.12": [xlsx],
    }

    return FileHandlerConfig(
        limits=limits if limits is not None else FileLimits(),
        chains=chains,
    )
