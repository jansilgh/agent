import math
from dataclasses import dataclass, fields

from agent_core.domain.content_part import (
    DocumentPart,
    ImagePart,
)


@dataclass(frozen=True)
class AttachmentTokenEstimates:
    tokens_per_image_unknown: int = 1000
    tokens_per_document_page: int = 1500
    tokens_per_document_unknown: int = 3000
    image_pixels_per_token: int = 750
    image_min_tokens: int = 85
    image_max_tokens: int = 1600

    def __post_init__(self) -> None:
        for item in fields(self):
            value = getattr(self, item.name)

            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{item.name} must be a positive integer.")

    def image(self, part: ImagePart) -> int:
        if part.width and part.height:
            estimate = math.ceil(part.width * part.height / self.image_pixels_per_token)
            return max(self.image_min_tokens, min(self.image_max_tokens, estimate))
        return self.tokens_per_image_unknown

    def document(self, part: DocumentPart) -> int:
        if part.pages:
            return part.pages * self.tokens_per_document_page
        return self.tokens_per_document_unknown
