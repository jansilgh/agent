# agent-core

A small, provider-agnostic Python library for building tool-using AI agents.

## Features

- Provider-agnostic orchestration via `AgentApplication` and a `Model` protocol, with built-in Gemini and GlobAI clients.
- Tool calling with JSON Schema argument validation.
- Conversation history divided in system, user, assistant, and tool messages with a context builder that enforces message and token budgets without splitting tool-call groups.
- Optional per-run JSON output, parsed and validated against a JSON Schema.
- Lifecycle observability through an `AgentObserver`; `NullObserver` by default and `LoggingObserver` for standard logging.
- Experimental, sandboxed tools for files (read/write/exists), directory listing and JSON reading, with protection against paths escaping the workspace root.
- File inputs mapped to provider specific formats.

## Installation

Built for Python 3.12.

```bash
pip install -e ".[all]"       # both providers
pip install -e ".[gemini]"    # Gemini only
pip install -e ".[globai]"    # GlobAI only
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
    context_builder=ContextBuilder(),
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

### Structured output

```python
from agent_core import StructuredOutputConfig

config = StructuredOutputConfig(
    schema={
        "type": "object",
        "properties": {"summary": {"type": "string"}},
        "required": ["summary"],
    },
)

result = app.run(text="Summarize the workspace.", output_config=config)
print(result.structured_output)
```

### Custom tools

Register a `Tool` (name, function, description, JSON Schema for parameters) in a `ToolRegistry`:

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
    )
)
```

## Run results

`app.run(...)` returns an `AgentRunResult` with the final `response` sting (or `None`), a `step_count` integer, a `status` (`COMPLETED`, `MAX_STEPS_REACHED`, `FAILED`), the tools called, tool errors, a `structured_output` if configured (or `None`), an `error` string (or `None`) and an `error_code` (or `None`) on failure (`MODEL_ERROR`, `INVALID_STRUCTURED_OUTPUT`, `OUTPUT_TRUNCATED`).

## Project layout

```
src/agent_core/
├── agent/    # orchestration: application, context, conversation, tool registry, observers
├── domain/   # core types and protocols: messages, Model, Tool, results, errors
├── infra/    # providers (gemini, globai), HTTP retry, workspace
└── tools/
```
