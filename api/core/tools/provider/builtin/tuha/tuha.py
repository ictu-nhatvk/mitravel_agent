from typing import Any

import requests

from core.tools.errors import ToolProviderCredentialValidationError
from core.tools.provider.builtin_tool_provider import BuiltinToolProviderController


class TuhaProvider(BuiltinToolProviderController):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """Validate Tuha API credentials by making a test API call. validate by getting a list of page
        
        Args:
            credentials (dict[str, Any]): The Tuha API credentials to validate.
        
        Raises:
            ToolProviderCredentialValidationError: If the credentials are invalid.
        """
        api_key = credentials.get("api_key")
        url = f"https://api-v2.tuha.vn/api/miagent/product/search?limit=1"
        
        try:
            response = requests.get(url, headers={"Api-Key": api_key})
            response.raise_for_status()  # Raises an HTTPError for bad responses
        except requests.exceptions.HTTPError as e:
            if response.status_code == 401:
                # Unauthorized, indicating invalid credentials
                raise ToolProviderCredentialValidationError("Invalid Tuha credentials: Unauthorized.")
            # Handle other potential HTTP errors
            raise ToolProviderCredentialValidationError("Error validating Tuha credentials")
        except requests.exceptions.RequestException as e:
            # Handle other exceptions, such as connection errors
            raise ToolProviderCredentialValidationError("Error validating Tuha credentials")
        