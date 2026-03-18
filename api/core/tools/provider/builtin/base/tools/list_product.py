from typing import Union

import requests

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetBoardActionsTool(BuiltinTool):
    """
    Tool for retrieving actions for a Trello board by its ID.
    """

    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:
        """
        Invoke the tool to retrieve actions for a Trello board by its ID.

        Args:
            user_id (str): The ID of the user invoking the tool.
            tool_parameters (dict[str, Union[str, int, bool]]): The parameters for the tool invocation, including the board ID.

        Returns:
            ToolInvokeMessage: The result of the tool invocation.
        """
        # api_key = self.runtime.credentials.get('base_api_key')
        api_key = tool_parameters.get("api_key")
        search = tool_parameters.get("search")
        shopId = tool_parameters.get("shopId")

        if not (api_key and shopId):
            return self.create_text_message("Missing required api_key or shopId")

        url = f"https://pos.pages.fm/api/v1/shops/{shopId}/products/variations"
        params = {
            "api_key": api_key
        }
        data = {
            "search": search
        }

        try:
            response = requests.get(url, params=params, json=data)
            response.raise_for_status()
            actions = response.json()
        except requests.exceptions.RequestException as e:
            return self.create_text_message("Failed to retrieve board actions")

        # list_product = 
        return self.create_text_message(text=f"Actions for get list product return {actions}")

