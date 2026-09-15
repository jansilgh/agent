from pathlib import Path

from domain.tool import Tool


def read_file(path: str) -> str:
    file_path = Path(path)

    if not file_path.is_file():
        raise ValueError(
            f'File not found: {path}'
        )

    return file_path.read_text(encoding='utf-8')


read_file_tool = Tool(
    name='read_file',
    function=read_file,
    description='Read the text contents of a file.',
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