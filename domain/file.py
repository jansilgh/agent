from dataclasses import dataclass
from pathlib import Path
import mimetypes
import base64

@dataclass
class File:
    path: Path

    @property
    def name(self):
        return self.path.name

    @property
    def mime_type(self):
        mime_type, _ = mimetypes.guess_type(self.path)

        if mime_type is None:
            raise ValueError(
                f'Could not determine MIME type for {self.path}'
            )

        return mime_type

    def read_bytes(self):
        return self.path.read_bytes()

    def read_base64(self):
        return base64.b64encode(
            self.read_bytes()
        ).decode('utf-8')

    def to_data_url(self):
        return (
            f'data:{self.mime_type};base64,{self.read_base64()}'
        )