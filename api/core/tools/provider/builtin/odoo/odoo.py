from typing import Any

from core.tools.errors import ToolProviderCredentialValidationError
from core.tools.provider.builtin_tool_provider import BuiltinToolProviderController


class OdooProvider(BuiltinToolProviderController):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """Validate Odoo API credentials.

        Credentials are entered at tool level (each agent can have different Odoo config),
        so no validation needed at provider level.
        """
        pass
