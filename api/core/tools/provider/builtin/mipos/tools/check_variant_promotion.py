from typing import Union

import requests

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class CheckVariantPromotionTool(BuiltinTool):

    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:
        api_key = tool_parameters.get("api_key")
        if not api_key:
            return self.create_text_message('API key is required')

        shop_id = tool_parameters.get("shop_id")
        if not shop_id:
            return self.create_text_message('Shop ID is required')

        variant_id = tool_parameters.get("variantId")
        sku = tool_parameters.get("sku")

        if not variant_id and not sku:
             return self.create_text_message('At least one of variantId or sku is required')

        url = f"https://pos-api.miagent.io/api/shops/{shop_id}/promotions/check-variant"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        
        params = {}
        if variant_id:
            params["variantId"] = variant_id
        if sku:
            params["sku"] = sku

        try:
            response = requests.get(url, headers=headers, params=params)
            if response.status_code >= 400:
                error_detail = response.text
                return self.create_text_message(f"Failed to check variant promotion: {response.status_code} - {error_detail}")
            result = response.json()
            
        except requests.exceptions.RequestException as e:
            return self.create_text_message(f"Failed to check variant promotion: {str(e)}")
        except Exception as e:
            return self.create_text_message(f"Error parsing response: {str(e)}")

        return self.create_text_message(text=f"Variant promotion info: {result}")
