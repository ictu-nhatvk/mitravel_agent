import json
import httpx
from typing import Any, Union
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class CreateOrderTool (BuiltinTool):
    """
    Tool for creating a new Tuha product.
    """

    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]
                ) -> Union[ToolInvokeMessage, list[ToolInvokeMessage]]:
        """
        Create a new order in Tuha system.
        Args:
            user_id (str): The ID of the user invoking the tool.
            tool_parameters (dict[str, Union[str, int, bool]]): The parameters for the tool invocation.

        Returns:
            ToolInvokeMessage: The result of the tool invocation.
        """
        # api_key = self.runtime.credentials.get("pancake_api_key")
        api_key = tool_parameters.get("api_key")
        username = tool_parameters.get("username")
        user_confirmed = tool_parameters.get("user_confirmed", "")
        mobile = tool_parameters.get("mobile")
        name = tool_parameters.get("name")
        city = tool_parameters.get("city")
        district_name = tool_parameters.get("district_name")
        ward_name = tool_parameters.get("ward_name")
        address = tool_parameters.get("address")
        products = tool_parameters.get("products", "")
        if not api_key:
            return self.create_text_message("Missing apikey required parameters")

        url = "https://api-v2.tuha.vn/api/miagent/order/store"

        header = {"Content-Type": "application/json", "Api-Key": api_key}
        data = {
            "username": username,
            "customer": {
                "name": name,
                "mobile": mobile,
                "city": city,
                "district_name": district_name,
                "ward_name": ward_name,
                "address": address
            },
            "products": json.loads(products),
            "order": {
                "status_id": 7,
                "user_confirmed": user_confirmed
            }
        }

        try:
            res = httpx.post(url, headers=header, json=data)
            if res.is_success:
                response_data = res.json()
                if response_data.get("success"):
                    order_data = response_data.get("data", {}).get("success", {})
                    item = order_data.get("item", {})
                    result = {
                        "order_id": order_data.get("order_id"),
                        "customer_name": item.get("customer_name"),
                        "mobile": item.get("mobile"),
                        "address": item.get("address"),
                        "total_qty": item.get("total_qty"),
                        "total_price": item.get("total_price"),
                        "created": item.get("created"),
                    }
                    return self.create_text_message(f"Order created successfully: {result}")
                else:
                    return self.create_text_message(f"Failed to create order: {response_data}")
            else:
                return self.create_text_message(
                    f"Failed to create order, status code: {res.status_code}, response: {res.text}"
                )
        except Exception as e:
            return self.create_text_message(f"Failed to create order. {e}")
