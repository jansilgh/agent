import requests

from domain.tool import Tool


def http_get(url: str) -> str:
    response = requests.get(
        url,
        timeout=10
    )

    response.raise_for_status()

    return response.text


http_get_tool = Tool(
    name='http_get',
    function=http_get,
    description='Retrieve the contents of a URL using an HTTP GET request.',
    parameters_schema={
        'type': 'object',
        'properties': {
            'url': {
                'type': 'string',
                'description': 'The URL to retrieve.'
            }
        },
        'required': ['url'],
        'additionalProperties': False,
    }
)