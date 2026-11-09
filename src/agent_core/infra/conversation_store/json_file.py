import json
import os
import tempfile
from pathlib import Path

from agent_core.agent.conversation import Conversation
from agent_core.infra.conversation_store.validation import validate_conversation_id


class JsonFileConversationStore:
    """Persists conversations as individual JSON files."""

    def __init__(self, directory: str | Path):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def _get_path(self, conversation_id: str) -> Path:
        validate_conversation_id(conversation_id)

        return self.directory / f"{conversation_id}.json"

    def save(self, conversation_id: str, conversation: Conversation) -> None:
        path = self._get_path(conversation_id)
        data = conversation.to_dict()

        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.directory,
                prefix=f".{conversation_id}.",
                suffix=".tmp",
                delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)

                json.dump(
                    data,
                    temporary_file,
                    ensure_ascii=False,
                    indent=2,
                    allow_nan=False,
                )

                temporary_file.flush()
                os.fsync(temporary_file.fileno())

            os.replace(temporary_path, path)

        except Exception:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

            raise

    def load(self, conversation_id: str) -> Conversation | None:
        path = self._get_path(conversation_id)

        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)

            return Conversation.from_dict(data)

        except FileNotFoundError:
            return None

        except (
            OSError,
            UnicodeError,
            json.JSONDecodeError,
            TypeError,
            ValueError,
        ) as exc:
            raise ValueError(
                f"Could not load conversation {conversation_id!r}: {exc}"
            ) from exc

    def delete(self, conversation_id: str) -> None:
        path = self._get_path(conversation_id)
        path.unlink(missing_ok=True)
