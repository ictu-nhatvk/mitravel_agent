from typing import Any

import requests

from core.tools.errors import ToolProviderCredentialValidationError
from core.tools.provider.builtin_tool_provider import BuiltinToolProviderController


class GetflyProvider(BuiltinToolProviderController):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """Validate getfly API credentials by making a test API call. validate by getting a list of customer
        """
        api_key = credentials.get("getfly_api_key")
        company_name = credentials.get("company_name")
        url = f"https://{company_name}.getflycrm.com/api/v6/accounts"
        header = {"X-API-KEY": api_key}
        try:
            response = requests.get(url, headers=header)
            response.raise_for_status()  # Raises an HTTPError for bad responses
        except requests.exceptions.HTTPError as e:
            if response.status_code == 401:
                # Unauthorized, indicating invalid credentials
                raise ToolProviderCredentialValidationError("Invalid Getfly credentials: Unauthorized.")
            # Handle other potential HTTP errors
            raise ToolProviderCredentialValidationError("Error validating Getfly credentials")
        except requests.exceptions.RequestException as e:
            # Handle other exceptions, such as connection errors
            raise ToolProviderCredentialValidationError("Error validating Getfly credentials")
        