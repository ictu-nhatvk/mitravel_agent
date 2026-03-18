from typing import Any, Union

import json
import httpx

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class CreateOrderTool (BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]
                ) -> Union[ToolInvokeMessage, list[ToolInvokeMessage]]:
        access_token = tool_parameters.get("access_token")
        if not access_token:
            return self.create_text_message('Invalid parameter access_token. '
                                            'Regarding information about security details,'
                                            'please refer to the Sapo docs:'
                                            'https://support.sapo.vn/oauth')
        store = tool_parameters.get("store")
        if not store:
            return self.create_text_message('Invalid parameter store')
        variant_id = tool_parameters.get("variant_id")
        quantity = tool_parameters.get("quantity")
        shipping_address = tool_parameters.get("shipping_address")
        phone = tool_parameters.get("phone")
        fullname = tool_parameters.get("fullname")

        url = f"https://{store}.mysapo.net/admin/orders.json"
            
        headers = {
            'X-Sapo-Access-Token': access_token
        }

        payload = {
            "order": {
                "line_items": [
                    {
                        "variant_id": variant_id,
                        "quantity": quantity
                    }
                ],
                "customer": {
                    "address1": shipping_address,
                    "phone": phone,
                    "name": fullname
                },
                "shipping_address": {
                    "address1": shipping_address,
                    "phone": phone,
                    "name": fullname
                }
            }
        }

        try:
            res = httpx.post(url, headers=headers, json=payload)
            if res.is_success:
                return self.create_text_message(f"Create order succesfully, \
                        status code: {res.status_code}, response: {res.text}")
            else:
                return self.create_text_message(
                    f"Failed to create order, \
                        status code: {res.status_code}, response: {res.text}"
                )
        except Exception as e:
            return self.create_text_message("Failed to create order. {}".format(e))