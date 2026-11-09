class ModelError(Exception):
    """Base class for expected model-provider operation failures."""


class ContextSummarizationError(ModelError):
    """The model did not produce a usable conversation summary."""


class ModelProviderError(ModelError):
    """An expected operational failure while communicating with a model provider."""

    def __init__(
        self,
        message: str,
        category: str = "provider_error",
        status_code: int | None = None,
    ):
        super().__init__(message)
        self.category = category
        self.status_code = status_code


class ModelProviderResponseError(ModelProviderError):
    """The provider returned a response that could not be interpreted."""

    def __init__(self, message: str):
        super().__init__(
            message=message,
            category="invalid_response",
        )
