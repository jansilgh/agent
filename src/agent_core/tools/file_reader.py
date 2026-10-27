from agent_core.domain.tool import Tool
from agent_core.infra.workspace import Workspace


def read_file(path: str, workspace: Workspace) -> str:
    file_path = workspace.resolve(path)

    if not file_path.is_file():
        raise ValueError(
            f'File not found: {path}'
        )

    return file_path.read_text(
        encoding='utf-8'
    )


def create_read_file_tool(workspace: Workspace) -> Tool:
    return Tool(
        name='read_file',
        function=read_file,
        description='Read the text contents of a file inside the workspace.',
        parameters_schema={
            'type': 'object',
            'properties': {
                'path': {
                    'type': 'string',
                    'description': 'Path of the text file to read.'
                }
            },
            'required': ['path'],
            'additionalProperties': False,
        },
        dependencies={
            'workspace': workspace
        }
    )