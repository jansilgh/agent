from jsonschema import validate

from domain.tool import Tool

class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def get_all(self) -> list[Tool]:
        return list(self._tools.values())

    def execute(self, name: str, arguments: dict) -> object:
        tool = self.get(name)

        if tool is None:
            raise ValueError(
                f'Unknown {name} tool.'
            )

        validate(
            instance=arguments,
            schema=tool.parameters
        )

        return tool.function(**arguments)
