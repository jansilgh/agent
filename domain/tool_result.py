from dataclasses import dataclass

@dataclass
class ToolResult:
    successful: bool
    content: str
    error: str | None = None

    def to_message_content(self) -> str:
        if self.successful:
            return self.content

        return f'ERROR: {self.error}'