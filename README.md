# agent-core

A small Python library for building tool-using AI agents.

## Features

- Provider-agnostic orchestration via `AgentApplication` and a `Model` protocol, with built-in Gemini and GlobAI clients.
- Tool calling with JSON Schema argument validation.
- Conversation history divided in system, user, assistant, and tool messages with a context builder that enforces message and token budgets without splitting tool-call groups.
- Optional per-run structured JSON output, parsed and validated against a JSON Schema, with automatic repair retries on invalid responses by default.
- Optional native structured output enforcement for Gemini and GlobAI, with prompt based fallback.
- Lifecycle observability through an `AgentObserver`; `NullObserver` by default and `LoggingObserver` for standard logging.
- Experimental, sandboxed tools for files (read/write/exists), directory listing and JSON reading, with protection against paths escaping the workspace root.
- File attachments with content sniffing, pluggable per-type adapter chains, resource limits, and provider mapping.
- Usage tracking with provider-reported token counting and locally measured latency.
- Optional conversation persistence through a JSON file store or a store in memory.
- Retrieval extension point: a `Retriever` protocol, a `create_retrieval_tool` factory and a BM25 reference retriever. Plug in your own vector store by implementing one method.
- Human in the loop approval: tools marked `requires_approval=True` run only after an `ApprovalHandler` approves the call. Denied by default.

## Installation

Built for Python 3.12.

```bash
pip install -e ".[all]"       # both providers and all file adapters
pip install -e ".[gemini]"    # Gemini only
pip install -e ".[globai]"    # GlobAI only
pip install -e ".[images]"    # Pillow image adapter
pip install -e ".[pdf]"       # pypdf PDF adapter
pip install -e ".[docx]"      # mammoth + defusedxml DOCX adapter
pip install -e ".[xlsx]"      # openpyxl + defusedxml XLSX/XLSM adapter
pip install -e ".[dev]"       # development tools
```

## Quick start

Providers are configured explicitly through constructor arguments.

```python
from agent_core import (
    AgentApplication,
    AgentRunStatus,
    ContextBuilder,
    Conversation,
    GeminiClient,
    LoggingObserver,
    ModelConfig,
    Workspace,
    create_default_tool_registry,
)

client = GeminiClient(
    config=ModelConfig(model_name="<model-name>"),
    base_url="<GEMINI_BASE_URL>",
    api_key="<GEMINI_API_KEY>",
)

app = AgentApplication(
    model=client,
    tool_registry=create_default_tool_registry(Workspace("lab")),
    context_strategy=ContextBuilder(),
    observer=LoggingObserver(),
)

conversation = Conversation(system_prompt="You are a helpful assistant.")
result = app.run(text="List the files in my workspace.", conversation=conversation)

if result.status == AgentRunStatus.COMPLETED:
    print(result.response)
else:
    print(result.error_code, result.error)
```

Reusing the same `Conversation` across calls keeps the history. A failed run does not modify it.

### File attachments

Attach files from a path or from bytes. Provide exactly one of `path` or `data`:

```python
from pathlib import Path

from agent_core import File

from_path = File(path=Path("report.pdf"))

from_bytes = File(
    data=downloaded_bytes,
    name="report.pdf",
    mime_type="application/pdf",
)

result = app.run(text="Summarize this document.", files=[from_bytes])
```

- `File` is immutable. Path-backed files derive `name` and an optional `mime_type` hint from the path and are read once at attach time.
- Bytes-backed files require non-empty `bytes` and a `name` label; `mime_type` is an optional hint. `File` never raises for unknown types.
- Pipeline: `sniff` (magic numbers first, text detection, then declared/extension tiebreakers) → per-type adapter chain → `<attached_file>` envelope → normalized `Attachment` parts.
- Failure policy: a bad, oversized, or unsupported file becomes a clear placeholder so `run()` does not fail because of one file. Warnings are recorded in `AgentRunResult.attachment_warnings` and logged.

#### Supported formats and extras

| Format | Extra | Default adapters |
|---|---|---|
| Plain text, Markdown, CSV, TSV, JSON, XML | core | `TextAdapter` |
| HTML | core | `HtmlAdapter` (strips scripts, styles, and explicitly hidden elements) |
| PNG, JPEG, WEBP | `images` | `ImagePassthroughAdapter` → `ImageReencodeAdapter` (or `[ImageReencodeAdapter()]` when `strip_image_metadata=True`) |
| GIF, BMP, TIFF | `images` | `ImageReencodeAdapter` |
| PDF | `pdf` | `PdfTextAdapter` (or `[PdfNativeAdapter(), PdfTextAdapter()]` when `native_pdf=True`) |
| DOCX | `docx` | `DocxAdapter` (via `mammoth` → HTML → text; images omitted) |
| XLSX, XLSM | `xlsx` | `XlsxAdapter` (visible sheets as CSV; macros not loaded) |

#### Default limits (`FileLimits`)

- `max_file_bytes`: 20 MiB; `max_total_bytes`: 50 MiB; `max_files_per_run`: 20
- `max_text_chars`: 100,000; `max_total_text_chars`: 200,000
- `max_pdf_pages`: 100
- `max_image_side`: 2048 px; `max_image_pixels`: 50,000,000; `max_image_bytes`: 5 MiB
- `max_sheets`: 10; `max_rows`: 1,000; `max_columns`: 50
- `zip_max_entries`: 10,000; `zip_max_uncompressed_bytes`: 100 MiB; `zip_max_ratio`: 100

#### Custom adapters

```python
from dataclasses import replace

from agent_core import (
    AdapterInput,
    AdapterResult,
    AgentApplication,
    TextPart,
    default_file_handler_config,
)


class UppercaseAdapter:
    name = "uppercase"

    def handle(self, request: AdapterInput) -> AdapterResult:
        return AdapterResult(parts=(TextPart(request.data.decode("utf-8").upper()),))


config = default_file_handler_config()
config = replace(config, chains={**config.chains, "text/plain": [UppercaseAdapter()]})
app = AgentApplication(..., file_handler_config=config)
```

Adapter contract:
- Return body parts only (no `<attached_file>` envelopes).
- Raise `AdapterRejected` (curated message, optional `code` and `notify`) when the file cannot be handled, or `AdapterUnavailable` with an install hint for missing optional dependencies.
- Any other exception becomes `ADAPTER_ERROR` with the exception type name only.
- Enforce output caps incrementally and never touch the network or disk.

#### Security model and limitations

- Attachment text is untrusted data. `<attached_file>` envelopes delimit it but cannot prevent prompt injection.
- Hidden-content stripping reduces but does not remove risk (HTML CSS classes, off-screen positioning, or white-on-white text are not detected; XLSX read-only mode does not detect hidden rows or columns).
- Parsers do not run in a subprocess sandbox or under a hard timeout; malformed PDFs or Office files can consume CPU. Use `FileLimits` and isolate untrusted inputs at the process/container level.
- No OCR. Legacy `.doc`, `.ppt`, `.pptx`, `.xls`, and HEIC are unsupported (HEIC is omitted from extras due to `pillow-heif` LGPL bundling concerns; plug in a custom adapter if needed).
- Image passthrough preserves EXIF metadata (including GPS) unless `default_file_handler_config(strip_image_metadata=True)` is used.
- Do not construct `File(path=...)` from untrusted or model-supplied paths without validating them; workspace confinement does not apply to `File`.
- Parts are fixed at attach time and are model-specific when `native_pdf=True` (sending native PDFs to a model that rejects them ends the run as `FAILED` / `MODEL_ERROR`).

### Persisting conversations

`AgentApplication.run()` can load and save conversations through a `ConversationStore`. The library includes:

- `InMemoryConversationStore`: stores conversations in memory for the lifetime of the process.
- `JsonFileConversationStore`: stores conversations as JSON files and loads them in later runs.

Pass both `conversation_id` and `store` to enable persistence:

```python
from agent_core import (
    AgentApplication,
    JsonFileConversationStore,
)

store = JsonFileConversationStore("./conversations")

result = app.run(
    text="List the files in my workspace.",
    conversation_id="session-001",
    store=store,
)
```

And later, possibly after restarting the process:

```python
result = app.run(
    text="Now summarize those files.",
    conversation_id="session-001",
    store=store,
)
```

Old conversations retain their system prompt, even if they are edited through an `AgentApplication` instance with a different `AgentApplication.system_prompt`.

### Persistence limitations

- Only completed runs are saved. A failed or incomplete run does not update the conversation.
- Only conversation format version 3 is readable; conversations saved by 0.4.0 or earlier cannot be loaded.
- Path-backed files are read once at attach time. Parts are fixed at attach time, so a conversation normalized with `native_pdf=True` may fail if resumed on a model that rejects native PDFs.
- Stores are not safe for concurrent runs on the same `conversation_id`. Last write wins.
- If saving fails (for example, non-serializable provider metadata or a disk error), `run()` raises and the result is not returned.
- Conversation IDs may only contain lowercase ASCII letters, digits, hyphens and underscores. Reserved names are not yet excluded.
- Stores grow with attachments. Images and PDFs are stored inline as base64 inside the conversation JSON, and the whole conversation is rewritten on every save. `InMemoryConversationStore` also keeps a serialized copy alongside the live `Conversation`.
- Stored data is not encrypted. Attachment bytes are written in clear text to the JSON files, or kept in process memory.

### Structured output

Request JSON output validated against a JSON Schema:

```python
from agent_core import StructuredOutputConfig

SCHEMA = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": ["billing", "technical", "other"]},
        "priority": {"type": "integer", "minimum": 1, "maximum": 5},
    },
    "required": ["category", "priority"],
    "additionalProperties": False,
}

config = StructuredOutputConfig(
    schema=SCHEMA,
    max_repair_attempts=2,
)


result = app.run(text="Classify this support request: (...)", output_config=config)

if result.status == AgentRunStatus.COMPLETED:
    print(result.structured_output)
    print(result.repair_attempts)
    print(result.repair_errors)
```

When the model returns invalid JSON or JSON that violates the schema, the agent
sends the validation error back to the model and requests a corrected response.

- `max_repair_attempts` defaults to 2. Set it to 0 to disable automatic retries.
- Each repair attempt consumes one agent step and contributes to usage tracking.
- Repair exchanges are not stored in the conversation history. Only the final
  valid response is persisted.
- `repair_attempts` reports the number of retries performed.
- `repair_errors` contains the validation errors that triggered those retries.

Optionally let the provider enforce the schema. Native enforcement is
optional through `ModelConfig.native_structured_output` (default: `False`):

```python
model = GeminiClient(
    ModelConfig(
        model_name="<model-name>",
        native_structured_output=True,
    ),
    base_url="<GEMINI_BASE_URL>",
    api_key="<GEMINI_API_KEY>",
)
```

Supported implementations:

- Gemini: `responseMimeType` and `responseSchema`.
- GlobAI: OpenAI-compatible `response_format` with `json_schema`.

Native enforcement is used only when no tools are sent. Otherwise the agent
uses prompted instructions.

Schema enforcement on the provider's side supports only a subset of JSON Schema.
The local `StructuredOutputValidator` remains authoritative and always validates
the final response. The repair loop also remains active when native enforcement
is enabled.

### Custom tools

Register a `Tool` (name, function, description, JSON Schema for parameters, and optionally `max_output_chars` (default 10,000) and `timeout_seconds` (default 30)) in a `ToolRegistry`:

```python
from agent_core import Tool, ToolRegistry

registry = ToolRegistry()
registry.register(
    Tool(
        name="echo",
        function=lambda text: text,
        description="Return the given text.",
        parameters_schema={
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
        max_output_chars=10_000,
        timeout_seconds=5.0,
    )
)
```
When a tool call hits timeout, the agent stops waiting for the result but the execution itself does not stop running. For example, a timed out tool call that creates a file and does not fail otherwise, eventually creates the file.

### Approval hook

Mark tools and provide an `ApprovalHandler`:

```python
from agent_core import ApprovalDecision, ApprovalRequest, Tool


class ConsoleApproval:
    def request_approval(self, request: ApprovalRequest) -> ApprovalDecision:
        answer = input(f"Allow {request.tool_name}({request.arguments})? [y/N] ")
        if answer.strip().lower() == "y":
            return ApprovalDecision.approve()
        return ApprovalDecision.deny("The user rejected the call.")


registry.register(Tool(..., requires_approval=True))

app = AgentApplication(
    model=model,
    tool_registry=registry,
    context_strategy=ContextBuilder(),
    approval_handler=ConsoleApproval(),
)
```

- Without an `approval_handler`, `DenyAllHandler` is used and gated tools never run.
  `AutoApproveHandler` approves everything.
- Arguments are validated before approval is requested.
- A denial is reported to the model as a tool error and the run continues.
  It appears in `AgentRunResult.tool_errors`.
- The handler blocks the run while waiting and is not subject to the tool
  timeout.
- If the handler raises, the run is aborted like any other unexpected error and
  the conversation is rolled back. Calls approved earlier in the same step have
  already run.
- Arguments are passed to the handler as a copy.
- Reasons returned by the handler are sent to the model. Do not put secrets in them.

### Retrieval

Implement `Retriever` to give an agent access to your own knowledge base:

```python
from agent_core import BM25Retriever, Document, ToolRegistry, create_retrieval_tool

retriever = BM25Retriever(
    [
        Document(
            id="refunds#0",
            text="Refunds are processed within 5 days.",
            metadata={"source": "refunds.md"},
        ),
    ]
)

registry = ToolRegistry()
registry.register(create_retrieval_tool(retriever))
```

Custom retrievers only need to match this shape:

```python
class MyRetriever:
    def retrieve(self, query: str, k: int) -> list[Document]: ...
```

- Results are returned most relevant first, at most `k`, with `Document.score` set when meaningful.
- The tool clips each document to `max_chars_per_document` and marks clipped entries with `"truncated": true`.
- `BM25Retriever` is keyword based, case and accent insensitive, no stemming, no synonyms. Serves as a reference.
- Retrieved text is untrusted input to the model.


## Run results

`app.run(...)` returns an `AgentRunResult` with:

- `response`: final response string, or `None`.
- `step_count`: number of agent steps consumed.
- `status`: `COMPLETED`, `MAX_STEPS_REACHED`, or `FAILED`.
- `tool_calls`: names of tools called.
- `tool_errors`: errors encountered during tool execution.
- `structured_output`: parsed and validated JSON, or `None`.
- `repair_attempts`: number of structured-output repair retries performed.
- `repair_errors`: validation errors that triggered repair retries.
- `attachment_warnings`: warnings produced while normalizing attached files.
- `error` and `error_code`: failure details, when applicable (an attachment larger than the context budget in the current run raises `ContextBudgetError` and ends the run with `FAILED` / `CONTEXT_ERROR`).
- `usage`: aggregate usage for the run.
- `steps_usage`: usage breakdown for each model call.
- `context_usage`: aggregate usage for context summarization calls.

### Usage

```python
usage = result.usage

print(f"Input tokens: {usage.input_tokens}")
print(f"Output tokens: {usage.output_tokens}")
print(f"Reasoning tokens: {usage.reasoning_tokens}")
print(f"Total tokens: {usage.total_tokens}")
print(f"Model-call latency: {usage.latency_seconds} s")

for item in result.steps_usage:
    print(
        f"Step {item.step}: "
        f"input={item.usage.input_tokens}, "
        f"output={item.usage.output_tokens}, "
        f"reasoning={item.usage.reasoning_tokens}, "
        f"latency={item.usage.latency_seconds} s"
    )
```

- Token counts are reported by the provider and are `None` when unavailable. `total_tokens` is `None` unless both input and output counts are known.
- `output_tokens` includes reasoning tokens when the provider reports them; `reasoning_tokens` exposes that part separately.
- Run-level totals sum the known values across steps. The context is resent on every step, so `input_tokens` is the total input processed over the run, not the size of the context.
- `latency_seconds` covers model calls only, including retries and backoff. It excludes context construction and tool execution.
- A run that returns with `FAILED` or `MAX_STEPS_REACHED` still reports the usage of the steps it completed.

## Token counting

Context strategies decide what to send to the model using a `TokenCounter`:

```python
class TokenCounter(Protocol):
    def count_message(self, message: Message) -> int: ...
```

The default is `ApproximateTokenCounter` (4 characters per token). It needs no
dependencies, is deterministic and is good enough to protect against runaway context.

### Plug a real tokenizer

Wrap any `str -> int` function with `TextTokenCounter`. Use the same counter in every
component that budgets tokens.

```python
import tiktoken

from agent_core import (
    ContextBuilder,
    ContextPolicy,
    SummarizationPolicy,
    SummarizingContextStrategy,
    TextTokenCounter,
)

encoding = tiktoken.get_encoding("cl100k_base")

counter = TextTokenCounter(
    lambda text: len(encoding.encode(text, disallowed_special=())),
    tokens_per_message=3,  # framing overhead, calibrate for each provider
)

strategy = ContextBuilder(
    policy=ContextPolicy(max_tokens=8000),
    token_counter=counter,
)
```

With summarization, pass the counter to the inner window as well if you provide your own
`inner`. The default inner reuses the counter you pass to the strategy.

```python
inner = ContextBuilder(policy=ContextPolicy(max_tokens=8000), token_counter=counter)

strategy = SummarizingContextStrategy(
    model=model,
    policy=SummarizationPolicy(trigger_tokens=6000),  # below the window's max_tokens
    inner=inner,
    token_counter=counter,  # must be the same object/behavior as inner's counter
)
```

Hugging Face `tokenizers` works the same way:

```python
from tokenizers import Tokenizer

tokenizer = Tokenizer.from_pretrained("<model-id>")
counter = TextTokenCounter(lambda text: len(tokenizer.encode(text).ids))
```

A tokenizer that matches the model behind each provider should be used.

### Writing a custom `TokenCounter`

Anything with `count_message(message) -> int` works. It must return a non-negative integer
and be deterministic. If it calls a remote token counting API, raise `ModelProviderError`
on expected failures so that the run then ends with `AgentRunErrorCode.CONTEXT_ERROR`
instead of an unhandled exception. Such a counter is called many times per run,
so you may want to cache it.

### What counters do and do not see

- Counters see messages only. Tool declarations and provider framing are not included,
  so provider reported `Usage.input_tokens` is higher than the summed estimate. Leave
  headroom in `max_tokens`.
- Attachments are estimated: text parts use the text counter, native images and documents
  use `AttachmentTokenEstimates`, and `tokens_per_attachment` adds a flat per-attachment
  overhead.
- `SummarizingContextStrategy` receives attachment names, IDs, and clipped text excerpts
  (`SummarizationPolicy.max_chars_per_attachment`), never native bytes. Once older turns
  are summarized, attachment content leaves the context and only the summary and `id` remain.
- Repair loop retries are appended after the context is built and are not budgeted.

## Project layout

```
src/agent_core/
├── agent/    # orchestration: application, context, conversation, tool registry, observers
├── domain/   # core types and protocols: messages, Model, Tool, results, errors
├── infra/    # providers, HTTP retry, workspace, conversation stores, retrieval
└── tools/    # tool factories
```
