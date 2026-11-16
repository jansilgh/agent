from queue import Empty, Queue
from threading import Thread
from typing import Any

from jsonschema import SchemaError, ValidationError, validate

from agent_core.agent.tool_result_formatter import ToolResultFormatter
from agent_core.domain.tool import Tool
from agent_core.domain.tool_call import ToolCall
from agent_core.domain.tool_result import ToolErrorCode, ToolResult


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}
        self.result_formatter = ToolResultFormatter()

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")

        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def get_all(self) -> list[Tool]:
        return list(self._tools.values())

    def execute_tool_call(self, tool_call: ToolCall) -> ToolResult:
        return self.execute(tool_call.name, tool_call.arguments)

    def validate_tool_call(self, tool_call: ToolCall) -> ToolResult | None:
        """Return a failed ToolResult if the call is invalid, else None."""
        tool = self.get(tool_call.name)

        if tool is None:
            return self._unknown_tool_result(tool_call.name)

        return self._validate_arguments(tool, tool_call.arguments)

    @staticmethod
    def _unknown_tool_result(name: str) -> ToolResult:
        return ToolResult(
            successful=False,
            content=f"Unknown tool: {name}",
            error=f"Unknown tool: {name}",
            error_code=ToolErrorCode.VALIDATION_ERROR,
        )

    @staticmethod
    def _validate_arguments(tool: Tool, arguments: dict) -> ToolResult | None:
        try:
            validate(instance=arguments, schema=tool.parameters_schema)

            conflicting_keys = set(arguments) & set(tool.dependencies)
            if conflicting_keys:
                raise ValueError(
                    "Arguments conflict with injected dependencies: "
                    f"{sorted(conflicting_keys)}"
                )

        except (ValidationError, SchemaError, ValueError) as exc:
            error = f"{type(exc).__name__}: {exc}"
            return ToolResult(
                successful=False,
                content=error,
                error=error,
                error_code=ToolErrorCode.VALIDATION_ERROR,
            )

        return None

    def execute(self, name: str, arguments: dict) -> ToolResult:
        tool = self.get(name)

        if tool is None:
            return self._unknown_tool_result(name)

        failure = self._validate_arguments(tool, arguments)

        if failure is not None:
            return failure

        result_queue: Queue[tuple[bool, Any]] = Queue(maxsize=1)

        def invoke_tool() -> None:
            try:
                result = tool.function(
                    **tool.dependencies,
                    **arguments,
                )
                result_queue.put((True, result))
            except Exception as exc:
                result_queue.put((False, exc))

        worker = Thread(
            target=invoke_tool,
            name=f"tool-{name}",
            daemon=True,
        )
        worker.start()
        worker.join(timeout=tool.timeout_seconds)

        if worker.is_alive():
            error = (
                f"Tool '{name}' exceeded its timeout of {tool.timeout_seconds} seconds."
            )
            return ToolResult(
                successful=False,
                content=error,
                error=error,
                error_code=ToolErrorCode.TIMEOUT,
            )

        try:
            succeeded, result = result_queue.get_nowait()
        except Empty:
            error = f"Tool '{name}' terminated without returning a result."
            return ToolResult(
                successful=False,
                content=error,
                error=error,
                error_code=ToolErrorCode.EXECUTION_ERROR,
            )

        if not succeeded:
            error = f"{type(result).__name__}: {result}"
            return ToolResult(
                successful=False,
                content=error,
                error=error,
                error_code=ToolErrorCode.EXECUTION_ERROR,
            )

        try:
            content = self.result_formatter.format(tool=tool, result=result)
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            return ToolResult(
                successful=False,
                content=error,
                error=error,
                error_code=ToolErrorCode.EXECUTION_ERROR,
            )

        return ToolResult(
            successful=True,
            content=content,
        )
