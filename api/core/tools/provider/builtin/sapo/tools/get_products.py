from typing import Union

import requests

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetProductsTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:
        access_token = tool_parameters.get("access_token")
        if not access_token:
            return self.create_text_message('Invalid parameter access_token. '
                                            'Regarding information about security details,'
                                            'please refer to the Sapo docs:'
                                            'https://support.sapo.vn/oauth')
        store = tool_parameters.get("store")
        if not store:
            return self.create_text_message('Invalid parameter store')
        query = tool_parameters.get("query")

        url = f"https://{store}.mysapo.net/admin/products.json"
        headers = {
            'X-Sapo-Access-Token': access_token
        }
        params = {
            'query': query
        }

        try:
            response = requests.get(url, params=params, headers=headers)
            response.raise_for_status()
            actions = response.json()
        except requests.exceptions.RequestException as e:
            return self.create_text_message("Failed to retrieve board actions")

        # list_product = 
        return self.create_text_message(text=f"Actions for get list product return {actions}")

