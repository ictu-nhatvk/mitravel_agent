import json
from typing import Union

import requests

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class CreateOrderTool(BuiltinTool):

    def _filter_order_fields(self, order: dict[str, Union[str, int, bool, list, dict, None]]) -> dict[str, Union[str, int, bool, list, dict, None]]:
        allowed_fields = {
            "id", "code", "status", "note", "paymentMethod", "paymentStatus",
            "subtotal", "discount", "shippingFee", "total", "paidAmount",
            "shippingName", "shippingPhone", "shippingAddress",
            "shippingWard", "shippingDistrict", "shippingProvince"
        }
        filtered_order = {k: v for k, v in order.items() if k in allowed_fields}
        
        # Filter items if present
        if "items" in order and isinstance(order["items"], list):
            allowed_item_fields = {
                "productName", "quantity", "price", "total", "variantSku", "variantAttrs"
            }
            filtered_order["items"] = [
                {k: v for k, v in item.items() if k in allowed_item_fields}
                for item in order["items"]
            ]
            
        return filtered_order

    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:
        api_key = tool_parameters.get("api_key")
        if not api_key:
            return self.create_text_message('API key is required')

        shop_id = tool_parameters.get("shop_id")
        if not shop_id:
            return self.create_text_message('Shop ID is required')

        items = tool_parameters.get("items")
        if not items:
            return self.create_text_message('Items is required')

        # Parse items if it's a string
        if isinstance(items, str):
            try:
                items = json.loads(items)
            except json.JSONDecodeError:
                return self.create_text_message('Invalid items format. Must be a valid JSON array.')

        shipping_name = tool_parameters.get("shippingName")
        if not shipping_name:
            return self.create_text_message('Customer name (shippingName) is required')

        shipping_phone = tool_parameters.get("shippingPhone", "")
        shipping_address = tool_parameters.get("shippingAddress", "")
        shipping_ward = tool_parameters.get("shippingWard", "")
        shipping_district = tool_parameters.get("shippingDistrict", "")
        shipping_province = tool_parameters.get("shippingProvince", "")
        note = tool_parameters.get("note", "")

        url = f"https://pos-api.miagent.io/api/shops/{shop_id}/orders"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "items": items,
            "shippingName": shipping_name,
            "shippingPhone": shipping_phone,
            "shippingAddress": shipping_address,
            "shippingWard": shipping_ward,
            "shippingDistrict": shipping_district,
            "shippingProvince": shipping_province,
            "note": note,
        }

        try:
            response = requests.post(url, headers=headers, json=payload)
            if response.status_code >= 400:
                error_detail = response.text
                return self.create_text_message(f"Failed to create order: {response.status_code} - {error_detail}")
            result = response.json()
            
            # Apply filter
            result = self._filter_order_fields(result)
            
        except requests.exceptions.RequestException as e:
            return self.create_text_message(f"Failed to create order: {str(e)}")
        except Exception as e:
            return self.create_text_message(f"Error parsing response: {str(e)}")

        return self.create_text_message(text=f"Order created successfully: {result}")
