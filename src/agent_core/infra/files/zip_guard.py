import io
import zipfile

from agent_core.domain.file_handling import AdapterRejected, FileLimits


def check_zip(data: bytes, limits: FileLimits) -> None:
    """Filter ZIP archives before they reach an OOXML parser."""

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            infos = zf.infolist()
    except (zipfile.BadZipFile, OSError) as exc:
        raise AdapterRejected("not a valid ZIP container") from exc

    if len(infos) > limits.zip_max_entries:
        raise AdapterRejected("too many entries")

    names = [info.filename for info in infos]

    if len(set(names)) != len(names):
        raise AdapterRejected("duplicate entries")

    total = 0

    for info in infos:
        if info.flag_bits & 0x1:
            raise AdapterRejected("encrypted entry")

        total += info.file_size

        if (
            info.file_size > 1_000_000
            and info.file_size / max(info.compress_size, 1) > limits.zip_max_ratio
        ):
            raise AdapterRejected("suspicious compression ratio")

    if total > limits.zip_max_uncompressed_bytes:
        raise AdapterRejected("declared uncompressed size too large")


def reject_xml_doctypes(data: bytes, limits: FileLimits) -> None:
    """Reject OOXML packages whose XML parts declare a DOCTYPE or ENTITY."""

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            for info in zf.infolist():
                if not info.filename.lower().endswith((".xml", ".rels")):
                    continue

                with zf.open(info) as handle:
                    head = handle.read(4096)

                if b"<!DOCTYPE" in head or b"<!ENTITY" in head:
                    raise AdapterRejected(
                        "the document declares an XML DOCTYPE or entity"
                    )

    except AdapterRejected:
        raise
    except (zipfile.BadZipFile, OSError, RuntimeError) as exc:
        raise AdapterRejected("the document contains unreadable XML data") from exc
