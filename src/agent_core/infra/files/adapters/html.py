import re
from dataclasses import dataclass
from html.parser import HTMLParser

from agent_core.domain.attachment import AttachmentWarningCode
from agent_core.domain.content_part import TextPart
from agent_core.domain.file_handling import (
    AdapterInput,
    AdapterRejected,
    AdapterResult,
    AdapterWarning,
)
from agent_core.infra.files.adapters.text import decode_text

_SKIP_TAGS = frozenset(
    {"script", "style", "noscript", "template", "svg", "iframe", "object", "embed"}
)

_VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)

_BLOCK_TAGS = frozenset(
    {
        "p",
        "div",
        "section",
        "article",
        "header",
        "footer",
        "nav",
        "aside",
        "ul",
        "ol",
        "table",
        "blockquote",
        "pre",
        "figure",
        "main",
        "form",
    }
)

_HEADING_TAGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})

_HIDDEN_STYLE = re.compile(
    r"(display\s*:\s*none"
    r"|visibility\s*:\s*hidden"
    r"|font-size\s*:\s*0(?:\.0+)?(?:px|pt|em|rem|%)?\s*(?:;|!|$)"
    r"|opacity\s*:\s*0(?:\.0+)?\s*(?:;|!|$))",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class HtmlText:
    """Normalized HTML text and extraction metadata."""

    text: str
    hidden_removed: int
    truncated: bool


def _is_hidden(
    tag: str,
    attrs: list[tuple[str, str | None]],
) -> bool:
    """Determine whether an element is explicitly hidden."""

    values = {name.lower(): (value or "") for name, value in attrs}

    if "hidden" in values:
        return True

    if values.get("aria-hidden", "").strip().lower() == "true":
        return True

    if tag == "input" and values.get("type", "").strip().lower() == "hidden":
        return True

    return bool(_HIDDEN_STYLE.search(values.get("style", "")))


class _HtmlTextParser(HTMLParser):
    """Extract visible HTML content as lightweight Markdown.

    Unclosed hidden or skipped elements suppress the rest of the document.
    """

    def __init__(self, max_chars: int):
        super().__init__(convert_charrefs=True)

        self.max_chars = max_chars
        self.output: list[str] = []
        self.output_length = 0

        self.title_parts: list[str] = []
        self.title_length = 0

        self.hidden_removed = 0
        self.truncated = False

        self.skip_tag: str | None = None
        self.skip_depth = 0

        self.in_title = False

        self.anchors: list[tuple[str, list[str]]] = []

        self.in_row = False
        self.row_cells = 0

    def _emit(self, value: str) -> None:
        """Append output without exceeding the configured character limit."""

        if not value:
            return

        remaining = self.max_chars - self.output_length

        if remaining <= 0:
            self.truncated = True
            return

        if len(value) > remaining:
            self.output.append(value[:remaining])
            self.output_length += remaining
            self.truncated = True
            return

        self.output.append(value)
        self.output_length += len(value)

    def _emit_title(self, value: str) -> None:
        """Capture title text separately, with a bounded buffer."""

        remaining = self.max_chars - self.title_length

        if remaining <= 0:
            if value:
                self.truncated = True
            return

        if len(value) > remaining:
            self.title_parts.append(value[:remaining])
            self.title_length += remaining
            self.truncated = True
            return

        self.title_parts.append(value)
        self.title_length += len(value)

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        if self.skip_tag is not None:
            if tag == self.skip_tag and tag not in _VOID_TAGS:
                self.skip_depth += 1
            return

        hidden = _is_hidden(tag, attrs)

        if hidden:
            self.hidden_removed += 1

            if tag not in _VOID_TAGS:
                self.skip_tag = tag
                self.skip_depth = 1

            return

        if tag in _SKIP_TAGS:
            if tag not in _VOID_TAGS:
                self.skip_tag = tag
                self.skip_depth = 1
            return

        if tag == "title":
            self.in_title = True
            return

        if tag in _HEADING_TAGS:
            level = int(tag[1])
            self._emit(f"\n{'#' * level} ")

        elif tag == "li":
            self._emit("\n- ")

        elif tag == "tr":
            self._emit("\n")
            self.in_row = True
            self.row_cells = 0

        elif tag in {"td", "th"} and self.in_row:
            if self.row_cells:
                self._emit(" | ")
            self.row_cells += 1

        elif tag == "a":
            values = dict(attrs)
            href = (values.get("href") or "")[:200]
            self.anchors.append((href, []))

        elif tag == "img":
            values = dict(attrs)
            alt = (values.get("alt") or "").strip()

            if alt:
                self._emit(f"[image: {alt}]")
            else:
                self._emit("[image]")

        elif tag == "br" or tag in _BLOCK_TAGS:
            self._emit("\n")

    def handle_endtag(self, tag: str) -> None:
        if self.skip_tag is not None:
            if tag == self.skip_tag:
                self.skip_depth -= 1

                if self.skip_depth == 0:
                    self.skip_tag = None
            return

        if tag == "title":
            self.in_title = False
            return

        if tag in _HEADING_TAGS or tag in _BLOCK_TAGS or tag == "tr":
            self._emit("\n")

        if tag == "tr":
            self.in_row = False
            self.row_cells = 0

        if tag == "a" and self.anchors:
            href, fragments = self.anchors.pop()
            anchor_text = "".join(fragments).strip()

            if href and href != anchor_text:
                self._emit(f" ({href})")

    def handle_data(self, data: str) -> None:
        text = re.sub(r"\s+", " ", data)

        if not text:
            return

        if self.skip_tag is not None:
            return

        if self.in_title:
            self._emit_title(text)
            return

        self._emit(text)

        for _, fragments in self.anchors:
            fragments.append(text)

    def close(self) -> None:
        super().close()


def html_to_text(html: str, max_chars: int) -> HtmlText:
    """Convert HTML into bounded, lightweight Markdown text."""

    if not isinstance(html, str):
        raise TypeError("html must be a string.")

    if isinstance(max_chars, bool) or not isinstance(max_chars, int):
        raise TypeError("max_chars must be an integer.")

    if max_chars < 0:
        raise ValueError("max_chars must be non-negative.")

    parser = _HtmlTextParser(max_chars)

    parser.feed(html)
    parser.close()

    title = "".join(parser.title_parts).strip()
    body = "".join(parser.output)

    if title:
        body = f"# {title}\n{body}"

    if len(body) > max_chars:
        body = body[:max_chars]
        parser.truncated = True

    body = re.sub(r"[ \t]+\n", "\n", body)
    body = re.sub(r"\n{3,}", "\n\n", body)
    body = body.strip()

    return HtmlText(
        text=body,
        hidden_removed=parser.hidden_removed,
        truncated=parser.truncated,
    )


class HtmlAdapter:
    """Extract visible text from HTML attachments."""

    name = "html"

    def handle(self, request: AdapterInput) -> AdapterResult:
        text, fallback = decode_text(request.data)

        result = html_to_text(
            text,
            request.limits.max_text_chars,
        )

        if not result.text:
            raise AdapterRejected("the document has no visible text")

        warnings: list[AdapterWarning] = []

        if fallback:
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.DECODE_FALLBACK,
                    message=f"HTML decoded using fallback encoding: {fallback}.",
                )
            )

        if result.hidden_removed:
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.HIDDEN_CONTENT_REMOVED,
                    message=(f"{result.hidden_removed} hidden elements were removed."),
                )
            )

        if result.truncated:
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.TRUNCATED,
                    message=(
                        "HTML text exceeded the maximum character limit "
                        f"of {request.limits.max_text_chars}."
                    ),
                )
            )

        return AdapterResult(
            parts=(TextPart(result.text),),
            warnings=tuple(warnings),
        )
