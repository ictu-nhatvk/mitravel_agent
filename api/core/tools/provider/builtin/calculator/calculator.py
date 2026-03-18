from typing import Any

from core.tools.errors import ToolProviderCredentialValidationError
from core.tools.provider.builtin.calculator.tools.calculate import CalculateTool
from core.tools.provider.builtin_tool_provider import BuiltinToolProviderController


class CalculatorProvider(BuiltinToolProviderController):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        try:
            CalculateTool().invoke(
                user_id='',
                tool_parameters={'expression': '1+1'},
            )
        except Exception as e:
            raise ToolProviderCredentialValidationError(str(e))
