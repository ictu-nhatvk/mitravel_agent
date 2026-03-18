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
                                            'please refer to the Nhanh docs:'
                                            'https://apidocs.nhanh.vn/#doi-access-token')
        app_id = tool_parameters.get("app_id")
        business_id = tool_parameters.get("business_id")
        name = tool_parameters.get("name")

        url = "https://open.nhanh.vn/api/product/search"

        params = {
            'version': '2.0',
            'appId': app_id,
            'businessId': business_id,
            'accessToken': access_token,
            'name': name,
        }

        try:
            response = requests.post(url, params=params)
            response.raise_for_status()
            actions = response.json()
        except requests.exceptions.RequestException as e:
            return self.create_text_message("Failed to retrieve board actions")

        # list_product = 
        return self.create_text_message(text=f"Actions for get list product return {actions}")

