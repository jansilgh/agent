class ModelError(Exception):
    """Base class for expected model-provider operation failures."""


class ModelProviderError(ModelError):
    """A request to a model provider failed operationally."""