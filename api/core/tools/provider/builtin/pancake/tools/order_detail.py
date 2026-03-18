from typing import Union

import requests

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetOrderDetail(BuiltinTool):

    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:

        # api_key = self.runtime.credentials.get('pancake_api_key')
        api_key = tool_parameters.get("api_key")
        orderId = tool_parameters.get("orderId")
        shopId = tool_parameters.get("shopId")

        if not (api_key and shopId):
            return self.create_text_message("Missing required api_key or shopId")

        url = f"https://pos.pages.fm/api/v1/shops/{shopId}/orders/{orderId}?api_key={api_key}"
     
        try:
            response = requests.get(url)
            response.raise_for_status()
            actions = response.json()
        except requests.exceptions.RequestException as e:
            return self.create_text_message("Failed to retrieve order detail")

        # list_product = 
        return self.create_text_message(text=f"Actions for get order detail return {actions}")

