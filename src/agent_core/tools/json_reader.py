import json

from agent_core.domain.tool import Tool
from agent_core.infra.workspace import Workspace


def read_json(path: str, workspace: Workspace):
    file_path = workspace.resolve(path)

    if not file_path.is_file():
        raise ValueError(
            f'File not found: {path}'
        )

    try:
        with file_path.open(
            'r',
            encoding='utf-8'
        ) as file:
            data = json.load(file)

    except json.JSONDecodeError as e:
        raise ValueError(
            f'Invalid JSON in {path}: {e}'
        )

    return data


def create_read_json_tool(workspace: Workspace) -> Tool:
    return Tool(
        name='read_json',
        function=read_json,
        description='Read and parse a JSON file inside the workspace.',
        parameters_schema={
            'type': 'object',
            'properties': {
                'path': {
                    'type': 'string',
                    'description': 'Path of the JSON file to read.'
                }
            },
            'required': ['path'],
            'additionalProperties': False,
        },
        dependencies={
            'workspace': workspace
        }
    )