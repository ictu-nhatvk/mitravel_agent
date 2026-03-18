from typing import Any

from core.tools.provider.builtin_tool_provider import BuiltinToolProviderController


class CurrencyConverterProvider(BuiltinToolProviderController):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """
        Currency converter tool does not require any credentials.
        """
        pass
