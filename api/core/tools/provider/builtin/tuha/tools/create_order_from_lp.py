import json
import httpx
from typing import Any, Union
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class CreateOrderFromLPTool (BuiltinTool):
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
        api_key = tool_parameters.get("api_key")
        user_created = tool_parameters.get("user_created")
        source_id = tool_parameters.get("source_id")
        bundle_id = tool_parameters.get("bundle_id")
        app_id = tool_parameters.get("app_id")
        mobile = tool_parameters.get("mobile")
        note_product = tool_parameters.get("note_product")
        note_quantity = tool_parameters.get("note_quantity")
        link = tool_parameters.get("link")


        if not (api_key):
            return self.create_text_message("Missing apikey required parameters")

        url = f"https://api-v2.tuha.vn/api/miagent/order/store"

        query_params = {
            "api_key": api_key,
            "user_created": user_created,
            "source_id": source_id,
            "bundle_id": bundle_id,
            "app_id": app_id
        }
        header = {"Content-Type": "application/json"}      
        data = {
            "mobile": mobile,
            "note_product": note_product,
            "note_quantity": note_quantity,
            "link": link
        }

        try:
            res = httpx.post(url, params=query_params, headers=header, json=data )
            res.raise_for_status()
            return self.create_text_message(f"Create order succesfully for mobile {mobile} with link {link}")
            # if res.is_success:
            #     return self.create_text_message(f"Create order succesfully for {bill_full_name} to {shipping_address} with shipping fee is {shipping_fee}")
            # else:
            #     return self.create_text_message(
            #         f"Failed to create order, \
            #             status code: {res.status_code}, response: {res.text}"
            #     )
        except Exception as e:
            return self.create_text_message("Failed to create order. {}".format(e))
