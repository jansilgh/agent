from infra.workspace import Workspace
from domain.tool import Tool


def create_read_file_tool(workspace: Workspace) -> Tool:

    def read_file(path: str) -> str:
        file_path = workspace.resolve(path)

        if not file_path.is_file():
            raise ValueError(
                f'File not found: {path}'
            )

        return file_path.read_text(encoding='utf-8')

    return Tool(
        name='read_file',
        function=read_file,
        description='Read the text contents of a file inside the workspace.',
        parameters={
            'type': 'object',
            'properties': {
                'path': {
                    'type': 'string',
                    'description': 'Path of the text file to read.'
                }
            },
            'required': ['path'],
            'additionalProperties': False,
        }
    )