import re
from dataclasses import dataclass, field

_MEDIA_TYPE_PATTERN = re.compile(r"[^\s/]+/[^\s/]+")


def _validate_media_type(media_type: str) -> None:
    if not isinstance(media_type, str) or not _MEDIA_TYPE_PATTERN.fullmatch(media_type):
        raise ValueError("media_type must have the form 'type/subtype'.")


def _validate_dimensions(**dimensions: int | None) -> None:
    for name, value in dimensions.items():
        if value is not None and (
            isinstance(value, bool) or not isinstance(value, int) or value <= 0
        ):
            raise ValueError(f"{name} must be a positive integer or None.")


def _validate_data(data: bytes) -> None:
    if not isinstance(data, bytes):
        raise TypeError("data must be bytes.")

    if not data:
        raise ValueError("data must not be empty.")


@dataclass(frozen=True)
class TextPart:
    text: str

    def __post_init__(self) -> None:
        if not isinstance(self.text, str):
            raise TypeError("text must be a string.")


@dataclass(frozen=True)
class ImagePart:
    data: bytes = field(repr=False)
    media_type: str
    width: int | None = None
    height: int | None = None

    def __post_init__(self) -> None:
        _validate_data(self.data)
        _validate_media_type(self.media_type)
        _validate_dimensions(width=self.width, height=self.height)


@dataclass(frozen=True)
class DocumentPart:
    data: bytes = field(repr=False)
    media_type: str
    name: str
    pages: int | None = None

    def __post_init__(self) -> None:
        _validate_data(self.data)
        _validate_media_type(self.media_type)

        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must be a non-empty string.")

        _validate_dimensions(pages=self.pages)


ContentPart = TextPart | ImagePart | DocumentPart
