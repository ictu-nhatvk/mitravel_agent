import ast
import operator
from typing import Any, Union

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class CalculateTool(BuiltinTool):
    """
    Safe mathematical expression calculator.
    Uses ast.parse for secure evaluation without exec/eval.
    """

    # Allowed operators
    OPERATORS: dict[type, Any] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    def _invoke(
        self,
        user_id: str,
        tool_parameters: dict[str, Any],
    ) -> Union[ToolInvokeMessage, list[ToolInvokeMessage]]:
        expression = tool_parameters.get('expression', '')

        if not expression:
            return self.create_text_message('Error: No expression provided.')

        try:
            result = self._safe_eval(expression)
            # Format result: avoid floating point artifacts
            if isinstance(result, float):
                if result.is_integer():
                    result = int(result)
                else:
                    # Round to avoid floating point artifacts like 0.1 + 0.2 = 0.30000000000000004
                    result = round(result, 10)
            return self.create_text_message(f'{expression} = {result}')
        except ZeroDivisionError:
            return self.create_text_message(f'Error: Division by zero in "{expression}"')
        except Exception as e:
            return self.create_text_message(f'Error calculating "{expression}": {str(e)}')

    def _safe_eval(self, expression: str) -> float | int:
        """
        Safely evaluate a mathematical expression using AST parsing.
        Only allows numbers and basic arithmetic operators.
        """
        # Clean expression
        expression = expression.strip()

        # Parse the expression
        tree = ast.parse(expression, mode='eval')

        # Evaluate the AST
        return self._eval_node(tree.body)

    def _eval_node(self, node: ast.expr) -> float | int:
        """Recursively evaluate an AST node."""
        if isinstance(node, ast.Constant):  # Python 3.8+
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError(f'Invalid constant: {node.value}')

        elif isinstance(node, ast.BinOp):
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            op_type = type(node.op)
            if op_type not in self.OPERATORS:
                raise ValueError(f'Unsupported operator: {op_type.__name__}')
            return self.OPERATORS[op_type](left, right)

        elif isinstance(node, ast.UnaryOp):
            operand = self._eval_node(node.operand)
            op_type = type(node.op)
            if op_type not in self.OPERATORS:
                raise ValueError(f'Unsupported unary operator: {op_type.__name__}')
            return self.OPERATORS[op_type](operand)

        elif isinstance(node, ast.Expression):
            return self._eval_node(node.body)

        else:
            raise ValueError(f'Unsupported expression type: {type(node).__name__}')
