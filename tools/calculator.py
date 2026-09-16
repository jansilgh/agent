import ast
import operator

from domain.tool import Tool


OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


def calculate(expression: str):
    tree = ast.parse(expression, mode='eval')

    def evaluate(node):
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value

            raise ValueError('Invalid constant.')

        if isinstance(node, ast.BinOp):
            operation = OPERATORS.get(type(node.op))

            if operation is None:
                raise ValueError('Unsupported operator.')

            return operation(
                evaluate(node.left),
                evaluate(node.right)
            )

        if isinstance(node, ast.UnaryOp):
            operation = OPERATORS.get(type(node.op))

            if operation is None:
                raise ValueError('Unsupported operator.')

            return operation(
                evaluate(node.operand)
            )

        raise ValueError('Invalid expression.')

    return evaluate(tree.body)


calculator = Tool(
    name='calculator',
    function=calculate,
    description='Calculate mathematical expressions.',
    parameters_schema={
        'type': 'object',
        'properties': {
            'expression': {
                'type': 'string',
                'description': 'A mathematical expression to calculate.'
            }
        },
        'required': ['expression'],
        'additionalProperties': False,
    }
)