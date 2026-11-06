import json
from typing import Any

from jsonschema import ValidationError, validate


class StructuredOutputError(ValueError):
    """Base exception for structured-output failures."""


class StructuredOutputParseError(StructuredOutputError):
    """Raised when the model response is not valid JSON."""


class StructuredOutputValidationError(StructuredOutputError):
    """Raised when parsed JSON does not match the requested schema."""


class StructuredOutputValidator:
    """Parses model output as JSON and validates it against a JSON Schema."""

    @staticmethod
    def validate(content: str, schema: dict[str, Any]) -> Any:
        try:
            data = json.loads(content)
        except json.JSONDecodeError as exc:
            raise StructuredOutputParseError(
                f"Model response is not valid JSON: {exc.msg}"
            ) from exc

        try:
            validate(instance=data, schema=schema)
        except ValidationError as exc:
            raise StructuredOutputValidationError(
                f"Model response does not match the schema at {exc.json_path}: "
                f"{exc.message}"
            ) from exc

        return data
