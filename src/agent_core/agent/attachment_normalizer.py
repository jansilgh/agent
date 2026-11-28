import hashlib
import logging
import secrets
from collections.abc import Sequence

from agent_core.domain.attachment import (
    Attachment,
    AttachmentWarning,
    AttachmentWarningCode,
)
from agent_core.domain.content_part import (
    ContentPart,
    DocumentPart,
    ImagePart,
    TextPart,
)
from agent_core.domain.file import File
from agent_core.domain.file_handling import (
    AdapterInput,
    AdapterRejected,
    FileHandlerConfig,
)
from agent_core.infra.files import envelope
from agent_core.infra.files.defaults import default_file_handler_config
from agent_core.infra.files.media_types import is_media_type_mismatch
from agent_core.infra.files.sniffing import sniff

logger = logging.getLogger(__name__)


class AttachmentNormalizer:
    """Normalize raw files into attachments for a model."""

    def __init__(self, config: FileHandlerConfig | None = None):
        if config is None:
            config = default_file_handler_config()

        self.config = config

    def normalize(self, files: Sequence[File]) -> list[Attachment]:
        """Normalize files independently preserving input order."""

        attachments: list[Attachment] = []
        total_bytes = 0
        total_text_chars = 0

        for index, file in enumerate(files):
            attachment_id = f"att_{secrets.token_hex(6)}"

            if index >= self.config.limits.max_files_per_run:
                attachment = self._placeholder(
                    file=file,
                    attachment_id=attachment_id,
                    reason=(
                        f"The run allows at most "
                        f"{self.config.limits.max_files_per_run} attached files."
                    ),
                    code=AttachmentWarningCode.BUDGET_EXCEEDED,
                )
                attachments.append(attachment)
                continue

            try:
                attachment, file_bytes, text_chars = self._normalize_file(
                    file=file,
                    attachment_id=attachment_id,
                    total_bytes=total_bytes,
                    total_text_chars=total_text_chars,
                )
            except Exception as exc:
                attachment = self._placeholder(
                    file=file,
                    attachment_id=attachment_id,
                    reason=type(exc).__name__,
                    code=AttachmentWarningCode.ADAPTER_ERROR,
                )
                file_bytes = 0
                text_chars = 0

            attachments.append(attachment)
            total_bytes += file_bytes
            total_text_chars += text_chars

            for warning in attachment.warnings:
                logger.warning(
                    "attachment %s: %s",
                    attachment.name,
                    warning.message,
                )

        return attachments

    def _normalize_file(
        self,
        *,
        file: File,
        attachment_id: str,
        total_bytes: int,
        total_text_chars: int,
    ) -> tuple[Attachment, int, int]:
        limits = self.config.limits

        try:
            if file.path is not None:
                size = file.path.stat().st_size
            else:
                assert file.data is not None
                size = len(file.data)
        except OSError:
            return (
                self._placeholder(
                    file=file,
                    attachment_id=attachment_id,
                    reason="The file could not be accessed.",
                    code=AttachmentWarningCode.READ_ERROR,
                ),
                0,
                0,
            )

        if size > limits.max_file_bytes:
            return (
                self._placeholder(
                    file=file,
                    attachment_id=attachment_id,
                    reason=(
                        f"File exceeds the maximum size of "
                        f"{limits.max_file_bytes} bytes."
                    ),
                    code=AttachmentWarningCode.TOO_LARGE,
                    size_bytes=size,
                ),
                0,
                0,
            )

        if total_bytes + size > limits.max_total_bytes:
            return (
                self._placeholder(
                    file=file,
                    attachment_id=attachment_id,
                    reason="The run's total attachment size budget was exceeded.",
                    code=AttachmentWarningCode.BUDGET_EXCEEDED,
                    size_bytes=size,
                ),
                0,
                0,
            )

        try:
            data = file.read_bytes()
        except OSError:
            return (
                self._placeholder(
                    file=file,
                    attachment_id=attachment_id,
                    reason="The file could not be read.",
                    code=AttachmentWarningCode.READ_ERROR,
                    size_bytes=size,
                ),
                0,
                0,
            )

        actual_size = len(data)

        if actual_size > limits.max_file_bytes:
            return (
                self._placeholder(
                    file=file,
                    attachment_id=attachment_id,
                    reason=(
                        f"File exceeds the maximum size of "
                        f"{limits.max_file_bytes} bytes."
                    ),
                    code=AttachmentWarningCode.TOO_LARGE,
                    size_bytes=actual_size,
                ),
                0,
                0,
            )

        if total_bytes + actual_size > limits.max_total_bytes:
            return (
                self._placeholder(
                    file=file,
                    attachment_id=attachment_id,
                    reason="The run's total attachment size budget was exceeded.",
                    code=AttachmentWarningCode.BUDGET_EXCEEDED,
                    size_bytes=actual_size,
                ),
                0,
                0,
            )

        digest = hashlib.sha256(data).hexdigest()
        detected = sniff(data, file.name, file.mime_type)
        media_type = detected.media_type

        warnings: list[AttachmentWarning] = []

        if is_media_type_mismatch(file.mime_type, media_type):
            warnings.append(
                AttachmentWarning(
                    code=AttachmentWarningCode.MEDIA_TYPE_MISMATCH,
                    message=(
                        f"Declared media type '{file.mime_type}' differs "
                        f"from detected media type '{media_type}'."
                    ),
                    attachment=file.name,
                )
            )

        chain = self.config.chain_for(media_type)

        if not chain:
            return (
                self._placeholder(
                    file=file,
                    attachment_id=attachment_id,
                    reason=f"No adapter supports media type '{media_type}'.",
                    code=AttachmentWarningCode.UNSUPPORTED_TYPE,
                    media_type=media_type,
                    size_bytes=actual_size,
                    sha256=digest,
                    warnings=warnings,
                ),
                actual_size,
                0,
            )

        adapter_result = None
        adapter_name = None
        failures: list[AttachmentWarning] = []

        for adapter in chain:
            try:
                adapter_result = adapter.handle(
                    AdapterInput(
                        data=data,
                        name=file.name,
                        media_type=media_type,
                        sha256=digest,
                        limits=limits,
                    )
                )
                adapter_name = adapter.name
                break

            except AdapterRejected as exc:
                failure = AttachmentWarning(
                    code=exc.code,
                    message=str(exc),
                    attachment=file.name,
                )
                failures.append(failure)

                if exc.notify:
                    warnings.append(failure)

            except Exception as exc:
                failure = AttachmentWarning(
                    code=AttachmentWarningCode.ADAPTER_ERROR,
                    message=type(exc).__name__,
                    attachment=file.name,
                )
                failures.append(failure)
                warnings.append(failure)

        if adapter_result is None:
            last = failures[-1]

            return (
                self._placeholder(
                    file=file,
                    attachment_id=attachment_id,
                    reason=last.message,
                    code=last.code,
                    media_type=media_type,
                    size_bytes=actual_size,
                    sha256=digest,
                    warnings=[w for w in warnings if w is not last],
                ),
                actual_size,
                0,
            )

        warnings.extend(
            AttachmentWarning(
                code=warning.code,
                message=warning.message,
                attachment=file.name,
            )
            for warning in adapter_result.warnings
        )

        body = adapter_result.parts
        text_chars = 0

        text_parts = [part for part in body if isinstance(part, TextPart)]

        if len(text_parts) == len(body):
            text = "\n".join(part.text for part in text_parts)
            remaining = limits.max_total_text_chars - total_text_chars

            if remaining <= 0:
                return (
                    self._placeholder(
                        file=file,
                        attachment_id=attachment_id,
                        reason="The run's total extracted text budget was exceeded.",
                        code=AttachmentWarningCode.BUDGET_EXCEEDED,
                        media_type=media_type,
                        size_bytes=actual_size,
                        sha256=digest,
                        warnings=warnings,
                    ),
                    actual_size,
                    0,
                )

            if len(text) > remaining:
                truncated_chars = len(text) - remaining
                text = envelope.truncate(text, remaining)[0]

                warnings.append(
                    AttachmentWarning(
                        code=AttachmentWarningCode.TRUNCATED,
                        message=(
                            "Extracted text exceeded the remaining run budget "
                            f"by {truncated_chars} characters."
                        ),
                        attachment=file.name,
                    )
                )

            text_chars = min(len(text), remaining)

            parts: tuple[ContentPart, ...] = (
                TextPart(
                    envelope.wrap(
                        attachment_id=attachment_id,
                        name=file.name,
                        media_type=media_type,
                        body=text,
                    )
                ),
            )

        else:
            assembled: list[ContentPart] = [
                TextPart(
                    envelope.label(
                        attachment_id=attachment_id,
                        name=file.name,
                        media_type=media_type,
                    )
                )
            ]

            for part in body:
                if isinstance(part, TextPart):
                    remaining = (
                        limits.max_total_text_chars - total_text_chars - text_chars
                    )

                    if remaining <= 0:
                        warnings.append(
                            AttachmentWarning(
                                code=AttachmentWarningCode.BUDGET_EXCEEDED,
                                message=(
                                    "The run's total extracted text budget "
                                    "was exceeded."
                                ),
                                attachment=file.name,
                            )
                        )
                        continue

                    text = part.text

                    if len(text) > remaining:
                        text = envelope.truncate(text, remaining)[0]

                        warnings.append(
                            AttachmentWarning(
                                code=AttachmentWarningCode.TRUNCATED,
                                message=(
                                    "Extracted text exceeded the remaining "
                                    "run budget and was truncated."
                                ),
                                attachment=file.name,
                            )
                        )

                    text_chars += min(len(part.text), remaining)

                    assembled.append(
                        TextPart(
                            envelope.wrap(
                                attachment_id=attachment_id,
                                name=file.name,
                                media_type=media_type,
                                body=text,
                            )
                        )
                    )
                elif isinstance(part, (ImagePart, DocumentPart)):
                    assembled.append(part)

            parts = tuple(assembled)

        attachment = Attachment(
            id=attachment_id,
            name=file.name,
            media_type=media_type,
            declared_media_type=file.mime_type,
            size_bytes=actual_size,
            sha256=digest,
            parts=parts,
            adapter=adapter_name,
            warnings=tuple(warnings),
        )

        return attachment, actual_size, text_chars

    @staticmethod
    def _placeholder(
        *,
        file: File,
        attachment_id: str,
        reason: str,
        code: AttachmentWarningCode,
        media_type: str = "application/octet-stream",
        size_bytes: int = 0,
        sha256: str | None = None,
        warnings: Sequence[AttachmentWarning] = (),
    ) -> Attachment:
        warning = AttachmentWarning(
            code=code,
            message=reason,
            attachment=file.name,
        )

        return Attachment(
            id=attachment_id,
            name=file.name,
            media_type=media_type,
            declared_media_type=file.mime_type,
            size_bytes=size_bytes,
            sha256=sha256,
            parts=(
                TextPart(
                    envelope.placeholder(
                        attachment_id=attachment_id,
                        name=file.name,
                        reason=reason,
                    )
                ),
            ),
            adapter=None,
            warnings=(*warnings, warning),
        )
