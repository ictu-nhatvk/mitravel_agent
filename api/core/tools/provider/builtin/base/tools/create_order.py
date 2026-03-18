import json
import httpx
from typing import Any, Union
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class CreateOrderTool (BuiltinTool):
    """
    Tool for creating a new Base product.
    """

    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]
                ) -> Union[ToolInvokeMessage, list[ToolInvokeMessage]]:
        """
        Invoke the tool to create a new Trello board.

        Args:
            user_id (str): The ID of the user invoking the tool.
            tool_parameters (dict[str, Union[str, int, bool]]): The parameters for the tool invocation.

        Returns:
            ToolInvokeMessage: The result of the tool invocation.
        """
        # api_key = self.runtime.credentials.get("base_api_key")
        api_key = tool_parameters.get("api_key")
        bill_full_name = tool_parameters.get("bill_full_name")
        bill_phone_number = tool_parameters.get("bill_phone_number")
        items = tool_parameters.get("items", "")
        warehouse_id = tool_parameters.get("warehouse_id")
        shipping_address = tool_parameters.get("shipping_address")
        shop_id = tool_parameters.get("shop_id")
        is_free_shipping = tool_parameters.get("is_free_shipping")
        shipping_fee = tool_parameters.get("shipping_fee")
        if not (api_key):
            return self.create_text_message("Missing apikey required parameters")

        url = f"https://pos.pages.fm/api/v1/shops/{shop_id}/orders"

        query_params = {
            "api_key": api_key
        }
        header = {"Content-Type": "application/json"}      
        data = {
            "bill_full_name": bill_full_name,
            "bill_phone_number": bill_phone_number,
            "items": json.loads(items),
            "warehouse_id": warehouse_id,
            "shipping_address": json.loads(shipping_address),
            "shop_id": shop_id,
            "is_free_shipping": is_free_shipping,
            "shipping_fee": shipping_fee
        }

        try:
            res = httpx.post(url, params=query_params, headers=header, json=data )
            if res.is_success:
                return self.create_text_message(f"Create order succesfully for {bill_full_name} to {shipping_address} with shipping fee is {shipping_fee}")
            else:
                return self.create_text_message(
                    f"Failed to create order, \
                        status code: {res.status_code}, response: {res.text}"
                )
        except Exception as e:
            return self.create_text_message("Failed to create order. {}".format(e))
