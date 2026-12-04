# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.5.0] 2026-12-4

### Added
- `Document` type and `Retriever` protocol (`retrieve(query, k) -> list[Document]`).
- `BM25Retriever`: in-memory keyword retriever employing BM25 as an experimental implementation.
- `create_retrieval_tool(retriever)` factory that exposes any `Retriever` as a tool with bounded, JSON-safe output.
- `Tool.requires_approval` flag and the `ApprovalHandler` protocol, with `ApprovalRequest` and `ApprovalDecision`, to gate tools.
- `DenyAllHandler`, the default, and `AutoApproveHandler`.
- `approval_handler` parameter on `AgentApplication` and `MainAgent`.
- `ToolErrorCode.DENIED`.
- `ToolRegistry.validate_tool_call()` to validate a call without executing it.
- File attachment pipeline: content sniffing, per-type adapter chains, `<attached_file>` envelopes, per-file and per-run limits (`FileLimits`), and warnings reported through `AgentRunResult.attachment_warnings` and `logging`.
- `Attachment`, `AttachmentWarning`, `AttachmentWarningCode`, `TextPart`, `ImagePart`, `DocumentPart`, `ContentPart`, `FileAdapter`, `AdapterInput`, `AdapterResult`, `AdapterWarning`, `AdapterRejected`, `AdapterUnavailable`, `FileHandlerConfig`, `AttachmentNormalizer`, `default_file_handler_config`.
- Adapters for text, images, PDF (text and optional native), HTML, DOCX, and XLSX/XLSM, with optional extras: `images`, `pdf`, `docx`, `xlsx`, `files`.
- `AttachmentTokenEstimates`; token counters now count attachments.
- `SummarizationPolicy.max_chars_per_attachment`.
- `ContextBudgetError`.
- `File(data=..., name=..., mime_type=...)` accepts in-memory bytes.

### Changed
- `UserMessage.files` is now `UserMessage.attachments`; `Conversation.add_user_message(files=...)` is now `attachments=...`.
- Files are normalized once, when attached. The detected type, not the extension, decides how a file is handled.
- `File` is a frozen dataclass; `mime_type` is an optional hint and never raises for unknown types.
- `TextTokenCounter(tokens_per_file=...)` is replaced by `tokens_per_attachment`.
- `ContextBuilder` raises `ContextBudgetError` instead of `ValueError`; the run ends as `FAILED` / `CONTEXT_ERROR`.
- Conversation serialization format is version 3. Conversations saved by 0.4.0 or earlier cannot be loaded.
- Tools with `requires_approval=True` are denied unless an `ApprovalHandler` approves them. Existing tools are unaffected since the flag defaults to `False`.
- `ModelConfig.stream` was removed. Non-streaming is the only mode.


## [0.4.0] - 2026-11-08

### Added
- Versioned JSON serialization and deserialization for conversations.
- `ConversationStore` protocol.
- `InMemoryConversationStore` for temporary conversation recall.
- `JsonFileConversationStore` for longer term conversation persistence in JSON files.
- Optional conversation loading and saving (after successful runs) through `AgentApplication.run()`.
- Codes for tool validation, execution and timeout errors.
- Per-tool timeout configuration.
- Usage tracking with provider-reported input, output and reasoning token counts and model-call latency, exposed as `Usage` and `StepUsage`.
- `ModelResponse.usage`, `AgentRunResult.usage` (aggregate) and `AgentRunResult.steps_usage` (per step).
- Usage parsing for Gemini and GlobAI responses.
- `ContextStrategy` protocol and `ContextResult`. `ContextBuilder` is the default windowing strategy.
- `SummarizingContextStrategy` and `SummarizationPolicy` for rolling summary of older turns applied at user turn boundaries.
- `ContextSummary` stored on `Conversation` and persisted by `to_dict()`/`from_dict()`.
- `AgentRunResult.context_usage` for summarization calls; `AgentRunResult.usage` now includes them.
- `AgentRunErrorCode.CONTEXT_ERROR` and `ContextSummarizationError`.
- Structured output repair loop: on parse or schema validation failure the agent sends the validation error back to the model and retries up to `StructuredOutputConfig.max_repair_attempts` (default 2). Repair exchanges are not stored in the conversation.
- `on_repair_attempt()` method to the `AgentObserver` protocol and implementations.
- `AgentRunResult.repair_attempts` and `AgentRunResult.repair_errors`.
- Optional native schema enforcement through `ModelConfig.native_structured_output`: Gemini `responseMimeType` + `responseSchema`, GlobAI `response_format` (`json_schema`). Used only when no tools are sent. Otherwise the prompted approach is used.
- Add `TextTokenCounter` as an adapter for integrating external text tokenizers
  with the `TokenCounter` protocol.
- Export `Message` types, `ToolCall`, `ToolResult` and `ToolErrorCode` from `agent_core`.

### Changed
- `ContextBuilder.build()` returns `ContextResult` instead of `list[Message]`.
- `AgentApplication` and `MainAgent` take `context_strategy` instead of `context_builder`.
- Conversation serialization format is now version 2. Version 1 data is still readable.
- `Model.chat()` accepts an optional `output_config`. Custom `Model` implementations must accept it.
- `AgentObserver` has a new `on_repair_attempt` method. Custom observers must implement it.
- Invalid structured output is now retried by default. Use `max_repair_attempts=0` for the previous behavior, ie not retrying by default.
- Schema validation errors include the JSON path of the failure.
- `StructuredOutputConfig.name` is validated (1-64 chars: letters, digits, `-`, `_`).

### Fixed
- A tool that terminated its worker thread without returning, eg by raising `SystemExit`, no longer blocks the agent. It is reported as an execution error.
- `ContextBuilder` now raises when the mandatory messages plus the newest context unit exceed the budget, instead of sending a context without conversation content.
- Provider token counts that are booleans are no longer accepted as counts.
- `SummarizingContextStrategy` no longer fails on custom summarizer prompts that contain literal braces.


## [0.3.0] - 2026-10-27

### Added
- Installable `agent-core` Python package.
- Optional `gemini` and `globai` provider dependency groups and access to both through `all`.
- Explicit provider configuration through constructor arguments.
- `NullObserver` as the default observer and `LoggingObserver` for standard Python logging.
- API exports from `agent_core`.
- `pyproject.toml` for dependency and build configuration.

### Changed
- Remove environment-variable loading from provider module initialization.

### Removed
- Remove the experimental calculator and HTTP GET tools from the current package.


## [0.2.0] - 2026-10-22

### Changed
- Report truncated model outputs with a dedicated agent run error code.
- Increase the default model output-token budget to 8192.
- Preserve original context-unit ordering without equality-based index lookups.
- Add configurable retries with exponential backoff, jitter, and Retry-After support to provider HTTP requests.


## [0.1.0] - 2026-10-21

### Added
- Provider-agnostic agent orchestration through `AgentApplication` and `MainAgent`.
- Model abstraction with GlobAI and Gemini provider clients.
- Conversation history with system, user, assistant, and tool messages.
- Basic context construction with message grouping and configurable message and token budgets.
- Registration, JSON Schema argument validation and result truncation for tools.
- Optional, per-run configurable structured JSON output parsing and JSON Schema validation.
- Agent lifecycle observation through a configurable observer interface.
- File input support for provider-specific message formatting.
- Workspace path resolution with protection against paths escaping the workspace root.
- Calculations, HTTP GET, workspace file operations, JSON reading, and directory listing experimental tools for testing.
- Development configuration through environment variables and `.env.example`.
