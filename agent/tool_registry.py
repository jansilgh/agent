from jsonschema import validate

from domain.tool import Tool
from domain.tool_result import ToolResult

class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def get_all(self) -> list[Tool]:
        return list(self._tools.values())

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
                schema=tool.parameters
            )

            result = tool.function(**arguments)

            return ToolResult(
                successful=True,
                content=str(result)
            )

        except Exception as e:
            return ToolResult(
                successful=False,
                content=f'Tool execution error: {e}'
            )