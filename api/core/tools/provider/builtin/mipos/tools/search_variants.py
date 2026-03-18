from typing import Union

import requests

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class SearchVariantsTool(BuiltinTool):

    def _filter_variant_fields(self, variant: dict[str, Union[str, int, bool, list, dict]], view: str = "detail") -> dict[str, Union[str, int, bool, list, dict]]:
        allowed_fields = {
            "id", "productName", "sku", "price", "customPrice",
            "hasCustomPrice", "attributesText", "variantImage", "variantVideos"
        }
        
        if view == "detail":
            allowed_fields.update({
                "productDescription",
                "effectivePrice", "totalDiscount",
                "appliedPromotions"
            })

        return {k: v for k, v in variant.items() if k in allowed_fields}

    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:
        q = tool_parameters.get("q")
        view = tool_parameters.get("view", "detail")

        if not q:
            return self.create_text_message('Invalid parameter: q (search query) is required')

        api_key = tool_parameters.get("api_key")
        if not api_key:
            return self.create_text_message('API key is required')

        shop_id = tool_parameters.get("shop_id")
        if not shop_id:
            return self.create_text_message('Shop ID is required')

        min_score = tool_parameters.get("min_score", "0.6")
        try:
            min_score = float(min_score)
        except (ValueError, TypeError):
            min_score = 0.6

        url = f"https://pos-api.miagent.io/api/shops/{shop_id}/variants/search"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        params = {
            "q": q,
            "minPrice": 0,
            "maxPrice": 0,
            "limit": 20,
            "offset": 0,
            "minScore": min_score,
            "matchingStrategy": "last",
            "typoTolerance": "true",
        }

        try:
            response = requests.get(url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            
            hits = []
            if "hits" in data and isinstance(data["hits"], list):
                hits = [self._filter_variant_fields(item, view) for item in data["hits"]]
                
        except requests.exceptions.RequestException as e:
            return self.create_text_message(f"Failed to search variants: {str(e)}")
        except Exception as e:
            return self.create_text_message(f"Error parsing response: {str(e)}")

        return self.create_text_message(text=f"Search results for '{q}': {hits}")

