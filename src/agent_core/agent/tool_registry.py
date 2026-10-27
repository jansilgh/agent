from jsonschema import validate

from agent_core.agent.tool_result_formatter import ToolResultFormatter
from agent_core.domain.tool import Tool
from agent_core.domain.tool_call import ToolCall
from agent_core.domain.tool_result import ToolResult


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}
        self.result_formatter = ToolResultFormatter()

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(
                f'Tool already registered: {tool.name}'
            )

        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def get_all(self) -> list[Tool]:
        return list(self._tools.values())

    def execute_tool_call(self, tool_call: ToolCall) -> ToolResult:
        return self.execute(
            tool_call.name,
            tool_call.arguments
        )

    def execute(self, name: str, arguments: dict) -> ToolResult:
        tool = self.get(name)

        if tool is None:
            return ToolResult(
                successful=False,
                content=f'Unknown tool: {name}'
            )

        try:
            validate(
                instance=arguments,
                schema=tool.parameters_schema
            )

            if set(tool.dependencies) & set(arguments):
                raise ValueError(
                    'Tool arguments conflict with tool dependencies.'
                )

            result = tool.function(
                **tool.dependencies,
                **arguments
            )

            formatted_result = self.result_formatter.format(
                tool,
                result
            )

            return ToolResult(
                successful=True,
                content=formatted_result
            )

        except Exception as e:
            return ToolResult(
                successful=False,
                content='',
                error=f'{type(e).__name__}: {e}'
            )