from pathlib import Path

from domain.tool import Tool


def file_exists(path: str) -> bool:
    file_path = Path(path)

    return file_path.exists()


file_exists_tool = Tool(
    name='file_exists',
    function=file_exists,
    description='Check whether a file or directory exists.',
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