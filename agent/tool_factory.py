from agent.tool_registry import ToolRegistry
from infra.workspace import Workspace

from tools.calculator import calculator
from tools.directory import create_list_directory_tool
from tools.file_exists import create_file_exists_tool
from tools.file_reader import create_read_file_tool
from tools.file_writer import create_write_file_tool
from tools.json_reader import create_read_json_tool
from tools.http import http_get_tool


def create_default_tool_registry(
        workspace: Workspace
) -> ToolRegistry:

    registry = ToolRegistry()

    registry.register(calculator)

    registry.register(
        create_read_file_tool(workspace)
    )

    registry.register(
        create_list_directory_tool(workspace)
    )

    registry.register(
        create_write_file_tool(workspace)
    )

    registry.register(
        create_file_exists_tool(workspace)
    )

    registry.register(
        create_read_json_tool(workspace)
    )

    return registry