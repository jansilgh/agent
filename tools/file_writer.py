from pathlib import Path

from domain.tool import Tool


WORKSPACE_ROOT = Path('.').resolve()


def write_file(path: str, content: str) -> str:
    file_path = (WORKSPACE_ROOT / path).resolve()

    if not file_path.is_relative_to(WORKSPACE_ROOT):
        raise ValueError(
            f'Path is outside the workspace: {path}'
        )

    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path.write_text(
        content,
        encoding='utf-8'
    )

    return f'File written successfully: {path}'


write_file_tool = Tool(
    name='write_file',
    function=write_file,
    description='Create or overwrite a text file inside the workspace.',
    parameters={
        'type': 'object',
        'properties': {
            'path': {
                'type': 'string',
                'description': 'Path of the file to write, relative to the workspace.'
            },
            'content': {
                'type': 'string',
                'description': 'Text content to write into the file.'
            }
        },
        'required': ['path', 'content'],
        'additionalProperties': False,
    }
)