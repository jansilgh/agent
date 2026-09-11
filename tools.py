class ToolRegistry:
    def __init__(self):
        self._tools = {}

    def register(self, name, function, description, parameters):
        self._tools[name] = {
            'function': function,
            'definition': {
                'type': 'function',
                'function': {
                    'name': name,
                    'description': description,
                    'parameters': parameters,
                },
            },
        }

    def get(self, name):
        return self._tools.get(name)

    def definitions(self):
        return [
            tool['definition']
            for tool in self._tools.values()
        ]

    def execute(self, name, arguments):

        tool = self._tools.get(name)

        if tool is None:
            raise ValueError(f'Unknown {name} tool.')

        function = tool['function']

        return function(**arguments)


def calculator(expression: str) -> str:
    try:
        result = eval(expression, {'__builtins__': {}}, {})
        return str(result)
    except Exception as e:
        return f'Error {e}'

registry = ToolRegistry()

registry.register(
    name='calculator',
    function=calculator,
    description='Calculates a math expression.',
    parameters={
        'type': 'object',
        'properties': {
            'expression': {
                'type': 'string',
                'description': 'Math expression to calculate.'
            }
        },
        'required': ['expression'],
    },
)