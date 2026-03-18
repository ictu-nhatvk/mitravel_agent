from typing import Union
import requests
import httpx
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetCustomerSource (BuiltinTool):
    """
    Tool for creating a new Getfly customer.
    """

    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]],) -> ToolInvokeMessage:
        """
        Invoke the tool to create a new Trello board.

        Args:
            user_id (str): The ID of the user invoking the tool.
            tool_parameters (dict[str, Union[str, int, bool]]): The parameters for the tool invocation.

        Returns:
            ToolInvokeMessage: The result of the tool invocation.
        """
        api_key = self.runtime.credentials.get("getfly_api_key")
        company_name = self.runtime.credentials.get("company_name")

        if not (api_key):
            return self.create_text_message("Missing apikey required parameters")

        url = f"https://{company_name}.getflycrm.com/api/v6/accounts/sources"

        header = {"Content-Type": "application/json","X-API-KEY": api_key}

        try:
            res = httpx.get(url, headers=header )
            data = res.json()
            if res.is_success:
                return self.create_text_message(f"Get customer source successfully data: {data}")
            else:
                return self.create_text_message(
                    f"Failed to get customer source, \
                        status code: {res.status_code}, response: {res.text}"
                )
        except Exception as e:
            return self.create_text_message("Failed to get customer source. {}".format(e))


