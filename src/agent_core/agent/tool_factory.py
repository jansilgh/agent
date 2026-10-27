from agent_core.agent.tool_registry import ToolRegistry
from agent_core.infra.workspace import Workspace
from agent_core.tools.directory import create_list_directory_tool
from agent_core.tools.file_exists import create_file_exists_tool
from agent_core.tools.file_reader import create_read_file_tool
from agent_core.tools.file_writer import create_write_file_tool
from agent_core.tools.json_reader import create_read_json_tool


def create_default_tool_registry(
        workspace: Workspace
) -> ToolRegistry:

    registry = ToolRegistry()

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