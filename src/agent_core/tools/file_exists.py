from agent_core.domain.tool import Tool
from agent_core.infra.workspace import Workspace


def file_exists(
    path: str,
    workspace: Workspace
) -> bool:
    file_path = workspace.resolve(path)

    return file_path.exists()


def create_file_exists_tool(workspace: Workspace) -> Tool:
    return Tool(
        name='file_exists',
        function=file_exists,
        description='Check whether a file or directory exists inside the workspace.',
        parameters_schema={
            'type': 'object',
            'properties': {
                'path': {
                    'type': 'string',
                    'description': 'Path of the file or directory to check.'
                }
            },
            'required': ['path'],
            'additionalProperties': False,
        },
        dependencies={
            'workspace': workspace
        }
    )