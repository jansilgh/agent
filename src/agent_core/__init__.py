"""Public API for the agent-core library."""

__version__ = "0.4.0"

from importlib import import_module
from typing import TYPE_CHECKING, Any

from agent_core.agent.agent_observer import AgentObserver
from agent_core.agent.application import AgentApplication
from agent_core.agent.approval_handlers import AutoApproveHandler, DenyAllHandler
from agent_core.agent.approximate_token_counter import ApproximateTokenCounter
from agent_core.agent.context import ContextBuilder
from agent_core.agent.context_policy import ContextPolicy
from agent_core.agent.context_strategy import ContextResult, ContextStrategy
from agent_core.agent.conversation import Conversation
from agent_core.agent.conversation_store import ConversationStore
from agent_core.agent.logging_observer import LoggingObserver
from agent_core.agent.null_observer import NullObserver
from agent_core.agent.summarization_policy import SummarizationPolicy
from agent_core.agent.summarizing_context import SummarizingContextStrategy
from agent_core.agent.text_token_counter import TextTokenCounter
from agent_core.agent.token_counter import TokenCounter
from agent_core.agent.tool_factory import create_default_tool_registry
from agent_core.agent.tool_registry import ToolRegistry
from agent_core.domain.agent_run_result import (
    AgentRunErrorCode,
    AgentRunResult,
    AgentRunStatus,
)
from agent_core.domain.approval import (
    ApprovalDecision,
    ApprovalHandler,
    ApprovalRequest,
)
from agent_core.domain.context_summary import ContextSummary
from agent_core.domain.document import Document
from agent_core.domain.file import File
from agent_core.domain.message import (
    AssistantMessage,
    Message,
    SystemMessage,
    ToolMessage,
    UserMessage,
)
from agent_core.domain.model import Model
from agent_core.domain.model_config import ModelConfig
from agent_core.domain.model_error import (
    ContextSummarizationError,
    ModelError,
    ModelProviderError,
    ModelProviderResponseError,
)
from agent_core.domain.model_response import ModelResponse
from agent_core.domain.retriever import Retriever
from agent_core.domain.structured_output_config import StructuredOutputConfig
from agent_core.domain.tool import Tool
from agent_core.domain.tool_call import ToolCall
from agent_core.domain.tool_result import ToolErrorCode, ToolResult
from agent_core.domain.usage import StepUsage, Usage
from agent_core.infra.conversation_store import (
    InMemoryConversationStore,
    JsonFileConversationStore,
)
from agent_core.infra.retrieval import BM25Retriever
from agent_core.infra.workspace import Workspace
from agent_core.tools.retrieval import create_retrieval_tool

if TYPE_CHECKING:
    from agent_core.infra.gemini.client import GeminiClient
    from agent_core.infra.globai.client import GlobAIClient

_PROVIDER_EXPORTS = {
    "GeminiClient": "agent_core.infra.gemini.client",
    "GlobAIClient": "agent_core.infra.globai.client",
}


def __getattr__(name: str) -> Any:
    """Load optional provider clients only when requested."""
    module_name = _PROVIDER_EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    module = import_module(module_name)
    value = getattr(module, name)
    globals()[name] = value
    return value


__all__ = [
    "AgentApplication",
    "AgentObserver",
    "AgentRunErrorCode",
    "AgentRunResult",
    "AgentRunStatus",
    "ApproximateTokenCounter",
    "ApprovalDecision",
    "ApprovalHandler",
    "ApprovalRequest",
    "AutoApproveHandler",
    "DenyAllHandler",
    "ContextBuilder",
    "ContextPolicy",
    "Conversation",
    "GeminiClient",
    "GlobAIClient",
    "LoggingObserver",
    "Model",
    "ModelConfig",
    "ModelError",
    "ModelProviderError",
    "ModelProviderResponseError",
    "ModelResponse",
    "NullObserver",
    "StructuredOutputConfig",
    "TextTokenCounter",
    "TokenCounter",
    "ToolRegistry",
    "ConversationStore",
    "create_default_tool_registry",
    "Tool",
    "StepUsage",
    "Usage",
    "File",
    "Workspace",
    "InMemoryConversationStore",
    "JsonFileConversationStore",
    "ContextResult",
    "ContextStrategy",
    "ContextSummary",
    "ContextSummarizationError",
    "SummarizationPolicy",
    "SummarizingContextStrategy",
    "AssistantMessage",
    "Message",
    "SystemMessage",
    "ToolCall",
    "ToolErrorCode",
    "ToolMessage",
    "ToolResult",
    "UserMessage",
    "BM25Retriever",
    "Document",
    "Retriever",
    "create_retrieval_tool",
]
