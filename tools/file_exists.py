from infra.workspace import Workspace
from domain.tool import Tool


def create_file_exists_tool(workspace: Workspace) -> Tool:

    def file_exists(path: str) -> bool:
        file_path = workspace.resolve(path)

        return file_path.exists()

    return Tool(
        name='file_exists',
        function=file_exists,
        description='Check whether a file or directory exists inside the workspace.',
        parameters={
            'type': 'object',
            'properties': {
                'path': {
                    'type': 'string',
                    'description': 'Path of the file or directory to check.'
                }
            },
            'required': ['path'],
            'additionalProperties': False,
        }
    )