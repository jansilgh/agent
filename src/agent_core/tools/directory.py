from agent_core.domain.tool import Tool
from agent_core.infra.workspace import Workspace


def list_directory(
    path: str = '.',
    workspace: Workspace | None = None
) -> list[str]:
    if workspace is None:
        raise ValueError('Workspace dependency is required.')

    directory = workspace.resolve(path)

    if not directory.is_dir():
        raise ValueError(
            f'Directory not found: {path}'
        )

    return [
        item.name
        for item in directory.iterdir()
    ]

def create_list_directory_tool(workspace: Workspace) -> Tool:
    return Tool(
        name='list_directory',
        function=list_directory,
        description=(
            'List the files and directories inside a directory in the workspace.'
        ),
        parameters_schema={
            'type': 'object',
            'properties': {
                'path': {
                    'type': 'string',
                    'description': 'Path of the directory to inspect.'
                }
            },
            'required': [],
            'additionalProperties': False,
        },
        dependencies={
            'workspace': workspace
        }
    )