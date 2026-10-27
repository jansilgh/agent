from agent_core.domain.tool import Tool
from agent_core.infra.workspace import Workspace


def write_file(
    path: str,
    content: str,
    workspace: Workspace
) -> str:
    file_path = workspace.resolve(path)

    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path.write_text(
        content,
        encoding='utf-8'
    )

    return f'File written successfully: {path}'


def create_write_file_tool(workspace: Workspace) -> Tool:
    return Tool(
        name='write_file',
        function=write_file,
        description='Create or overwrite a text file inside the workspace.',
        parameters_schema={
            'type': 'object',
            'properties': {
                'path': {
                    'type': 'string',
                    'description': (
                        'Path of the file to write, relative to the workspace.'
                    ),
                },
                'content': {
                    'type': 'string',
                    'description': 'Text content to write into the file.'
                }
            },
            'required': ['path', 'content'],
            'additionalProperties': False,
        },
        dependencies={
            'workspace': workspace
        }
    )