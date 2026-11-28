import mimetypes
import re
from dataclasses import dataclass, field
from pathlib import Path

_MIME_TYPE_PATTERN = re.compile(r"[^\s/]+/[^\s/]+")


@dataclass(frozen=True)
class File:
    """A file attached to a message, backed by a path or by bytes.

    Provide exactly one of `path` or `data`.

    Path backed: `name` and `mime_type` are derived from the path and cannot be
    overridden. The file is read once, when the message is attached, never later.
    Its existence is not checked here.

    Bytes backed: `data` must be nonempty bytes. `name` is required and is a
    display label only. `mime_type` is an optional declared hint.

    `mime_type` is never authoritative. The library detects the real type from
    the content.
    """

    path: Path | None = None
    data: bytes | None = field(default=None, repr=False)
    name: str = ""
    mime_type: str = ""

    def __post_init__(self) -> None:
        if (self.path is None) == (self.data is None):
            raise ValueError("File requires exactly one of 'path' or 'data'.")

        if self.path is not None:
            self._init_path_backed(self.path)
        else:
            self._validate_bytes_backed()

    def _init_path_backed(self, raw_path: Path) -> None:
        path = Path(raw_path)
        name = path.name
        mime_type, _ = mimetypes.guess_type(path)

        if not name:
            raise ValueError(f"Could not determine a file name for {path}")

        if self.name not in ("", name):
            raise ValueError("name is derived from path and cannot be overridden.")

        if self.mime_type not in ("", mime_type or ""):
            raise ValueError("mime_type is derived from path and cannot be overridden.")

        object.__setattr__(self, "path", path)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "mime_type", mime_type or "")

    def _validate_bytes_backed(self) -> None:
        if not isinstance(self.data, bytes):
            raise TypeError("data must be bytes.")

        if not self.data:
            raise ValueError("data must not be empty.")

        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Bytes backed files require non empty names.")

        if self.mime_type and not _MIME_TYPE_PATTERN.fullmatch(self.mime_type):
            raise ValueError("mime_type must have the form 'image/png' when provided.")

    def read_bytes(self) -> bytes:
        if self.data is not None:
            return self.data

        if self.path is None:
            raise ValueError("File has neither path nor data.")

        return self.path.read_bytes()
