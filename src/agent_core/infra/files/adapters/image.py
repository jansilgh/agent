import io
from collections.abc import Sequence
from typing import Any

from agent_core.domain.attachment import AttachmentWarningCode
from agent_core.domain.content_part import ImagePart
from agent_core.domain.file_handling import (
    AdapterInput,
    AdapterRejected,
    AdapterResult,
    AdapterUnavailable,
    AdapterWarning,
)

_ALLOWED_FORMATS = ["PNG", "JPEG", "WEBP", "GIF", "BMP", "TIFF"]
_FORMAT_TO_MEDIA = {
    "PNG": "image/png",
    "JPEG": "image/jpeg",
    "WEBP": "image/webp",
}
_PNG_MODES = frozenset({"1", "P", "PA", "LA", "RGBA"})
_RGB_MODES = frozenset({"CMYK", "YCbCr", "LAB", "HSV"})


class ImagePassthroughAdapter:
    """Pass validated PNG, JPEG, and WEBP images through unchanged."""

    name = "image_passthrough"

    def __init__(
        self, accepted: Sequence[str] = ("image/png", "image/jpeg", "image/webp")
    ):
        self.accepted = frozenset(accepted)

    def handle(self, request: AdapterInput) -> AdapterResult:
        if request.media_type not in self.accepted:
            raise AdapterRejected(
                "media type not accepted for passthrough",
                notify=False,
            )

        Image, _ = _pillow()
        limits = request.limits

        with _open_checked(Image, request) as im:
            if _FORMAT_TO_MEDIA.get(im.format or "") != request.media_type:
                raise AdapterRejected(
                    "image format does not match the detected type", notify=False
                )

            width, height = im.size

            if max(width, height) > limits.max_image_side:
                raise AdapterRejected("image exceeds the side limit", notify=False)

            if len(request.data) > limits.max_image_bytes:
                raise AdapterRejected("image exceeds the byte limit", notify=False)

            im.load()

        return AdapterResult(
            parts=(ImagePart(request.data, request.media_type, width, height),)
        )


class ImageReencodeAdapter:
    """Normalize, strip metadata from, and downscale images to PNG or JPEG."""

    name = "image_reencode"

    def handle(self, request: AdapterInput) -> AdapterResult:
        Image, ImageOps = _pillow()
        limits = request.limits
        warnings: list[AdapterWarning] = []

        with _open_checked(Image, request) as opened:
            try:
                opened.load()
            except Exception as exc:
                raise AdapterRejected("the image could not be decoded") from exc

            original_mode = opened.mode
            im = ImageOps.exif_transpose(opened)

        target_fmt = (
            "PNG"
            if original_mode in _PNG_MODES or im.getcolors(256) is not None
            else "JPEG"
        )
        im = _normalize_mode(im)

        if max(im.size) > limits.max_image_side:
            im.thumbnail(
                (limits.max_image_side, limits.max_image_side),
                Image.Resampling.LANCZOS,
            )
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.DOWNSCALED,
                    message=(
                        f"Image downscaled to fit within "
                        f"{limits.max_image_side}px."
                    ),
                )
            )

        encoded, target_fmt, im = _encode_within_budget(
            Image, im, target_fmt, limits.max_image_bytes
        )
        target_media = "image/png" if target_fmt == "PNG" else "image/jpeg"
        warnings.append(
            AdapterWarning(
                code=AttachmentWarningCode.REENCODED,
                message=f"re-encoded as {target_fmt}; metadata removed",
            )
        )

        return AdapterResult(
            parts=(ImagePart(encoded, target_media, im.width, im.height),),
            warnings=tuple(warnings),
        )


class ImageToPngAdapter:
    """Optional adapter that converts any supported image to PNG."""

    name = "image_to_png"

    def handle(self, request: AdapterInput) -> AdapterResult:
        Image, ImageOps = _pillow()
        limits = request.limits
        warnings: list[AdapterWarning] = []

        with _open_checked(Image, request) as opened:
            try:
                opened.load()
            except Exception as exc:
                raise AdapterRejected("the image could not be decoded") from exc

            im = ImageOps.exif_transpose(opened)

        im = _normalize_mode(im)

        if max(im.size) > limits.max_image_side:
            im.thumbnail(
                (limits.max_image_side, limits.max_image_side),
                Image.Resampling.LANCZOS,
            )
            warnings.append(
                AdapterWarning(
                    code=AttachmentWarningCode.DOWNSCALED,
                    message=(
                        f"Image downscaled to fit within "
                        f"{limits.max_image_side}px."
                    ),
                )
            )

        encoded = _encode(im, "PNG", quality=85)
        if len(encoded) > limits.max_image_bytes:
            raise AdapterRejected(
                "the image cannot be reduced under the byte limit",
                code=AttachmentWarningCode.TOO_LARGE,
            )

        warnings.append(
            AdapterWarning(
                code=AttachmentWarningCode.REENCODED,
                message="re-encoded as PNG; metadata removed",
            )
        )

        return AdapterResult(
            parts=(ImagePart(encoded, "image/png", im.width, im.height),),
            warnings=tuple(warnings),
        )


def _pillow() -> tuple[Any, Any]:
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise AdapterUnavailable(
            "Image support is not installed (pip install 'agent-core[images]')."
        ) from exc
    return Image, ImageOps


def _open_checked(Image: Any, request: AdapterInput) -> Any:
    """Open with an explicit allowlist and enforce pixel/animation limits before load()."""
    try:
        im = Image.open(io.BytesIO(request.data), formats=_ALLOWED_FORMATS)
    except Exception as exc:
        raise AdapterRejected("the image could not be decoded") from exc

    width, height = im.size

    if width * height > request.limits.max_image_pixels:
        im.close()
        raise AdapterRejected(
            "the image has too many pixels", code=AttachmentWarningCode.TOO_LARGE
        )

    if getattr(im, "is_animated", False) or getattr(im, "n_frames", 1) > 1:
        im.close()
        raise AdapterRejected(
            "animated images are not supported",
            code=AttachmentWarningCode.ANIMATED_IMAGE,
        )

    return im


def _normalize_mode(im: Any) -> Any:
    mode = im.mode
    if mode in ("P", "PA"):
        if "transparency" in im.info or mode == "PA":
            return im.convert("RGBA")
        return im.convert("RGB")
    if mode == "LA":
        return im.convert("RGBA")
    if mode in ("L", "RGB", "RGBA"):
        return im
    if mode == "1":
        return im.convert("L")
    if mode in _RGB_MODES:
        return im.convert("RGB")
    if mode.startswith("I;16") or mode in ("I", "F"):
        return (
            im.convert("I")
            .point(lambda v: max(0, min(255, int(v / 256))))
            .convert("L")
        )
    return im.convert("RGB")


def _encode(im: Any, fmt: str, quality: int) -> bytes:
    buffer = io.BytesIO()
    if fmt == "PNG":
        im.save(buffer, "PNG", optimize=True)
    else:
        im.convert("RGB").save(buffer, "JPEG", quality=quality, optimize=True)
    return buffer.getvalue()


def _shrink(Image: Any, im: Any) -> Any:
    next_w = max(1, int(im.width * 0.75))
    next_h = max(1, int(im.height * 0.75))
    resized = im.copy()
    resized.thumbnail((next_w, next_h), Image.Resampling.LANCZOS)
    return resized


def _encode_within_budget(
    Image: Any,
    im: Any,
    fmt: str,
    max_bytes: int,
) -> tuple[bytes, str, Any]:
    if fmt == "PNG":
        encoded = _encode(im, "PNG", quality=85)
        if len(encoded) <= max_bytes:
            return encoded, "PNG", im

        current = im
        for _ in range(5):
            current = _shrink(Image, current)
            encoded = _encode(current, "PNG", quality=85)
            if len(encoded) <= max_bytes:
                return encoded, "PNG", current

        if current.mode in ("RGBA", "LA"):
            raise AdapterRejected(
                "the image cannot be reduced under the byte limit",
                code=AttachmentWarningCode.TOO_LARGE,
            )
        fmt = "JPEG"
        im = current

    for quality in (85, 75, 65):
        encoded = _encode(im, "JPEG", quality=quality)
        if len(encoded) <= max_bytes:
            return encoded, "JPEG", im

    current = im
    for _ in range(5):
        current = _shrink(Image, current)
        encoded = _encode(current, "JPEG", quality=65)
        if len(encoded) <= max_bytes:
            return encoded, "JPEG", current

    raise AdapterRejected(
        "the image cannot be reduced under the byte limit",
        code=AttachmentWarningCode.TOO_LARGE,
    )
