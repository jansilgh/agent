from pathlib import Path

from domain.tool import Tool


def list_directory(path: str = '.') -> list[str]:
    directory = Path(path)

    if not directory.is_dir():
        raise ValueError(
            f'Directory not found: {path}'
        )

    return [
        item.name
        for item in directory.iterdir()
    ]


list_directory_tool = Tool(
    name='list_directory',
    function=list_directory,
    description='List the files and directories inside a directory.',
    parameters={
        'type': 'object',
        'properties': {
            'path': {
                'type': 'string',
                'description': 'Path of the directory to inspect.'
            }
        },
        'required': [],
        'additionalProperties': False,
    }
)