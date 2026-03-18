from typing import Any
import httpx


from core.tools.errors import ToolProviderCredentialValidationError
from core.tools.provider.builtin_tool_provider import BuiltinToolProviderController


class KiotVietProvider(BuiltinToolProviderController):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """Validate KiotViet API credentials by making a test API call to get an access token.
        """
        client_id = credentials.get("client_id")
        client_secret = credentials.get("client_secret")
        url = "https://id.kiotviet.vn/connect/token"
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        data = {
            "scopes": "PublicApi.Access",
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret
        }
        
        try:
            response = httpx.post(url, data=data, headers=headers)
            response.raise_for_status()  # Raises an HTTPError for bad responses
            
        except httpx.HTTPError as e:
            if response.status_code == 401:
                raise ToolProviderCredentialValidationError("Invalid KiotViet credentials: Unauthorized.")
            raise ToolProviderCredentialValidationError(f"Error validating KiotViet credentials: {str(e)}")
            
        except httpx.RequestError as e:
            raise ToolProviderCredentialValidationError(f"Connection error while validating KiotViet credentials: {str(e)}")
        