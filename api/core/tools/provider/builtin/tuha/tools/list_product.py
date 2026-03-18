from typing import Any
import httpx

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetProductActionsTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]) -> ToolInvokeMessage:
        api_key = tool_parameters.get("api_key")
        keyword = tool_parameters.get("keyword")
        limit = tool_parameters.get("limit", 10)
        view = tool_parameters.get("view", "detail")

        if not api_key:
            return self.create_text_message("Missing required api_key")

        url = "https://api-v2.tuha.vn/api/miagent/product/search"
        params = {
            "keyword": keyword,
            "limit": limit
        }

        try:
            res = httpx.get(url, params=params, headers={"Api-Key": api_key})
            res.raise_for_status()

            if res.status_code == 200:
                response_data = res.json()
                if response_data.get("success"):
                    data = response_data.get("data", {})
                    items = data.get("items", [])
                    # Chỉ lấy các trường cần thiết
                    filtered_items = []
                    for item in items:
                        product_data = {
                            "product_id": item.get("id"),
                            "code": item.get("code"),
                            "name": item.get("name"),
                            "price": item.get("price"),
                            "ton_kho": item.get("ton_kho"),
                            "image_url": item.get("image_url"),
                        }

                        if view == "detail":
                            product_data.update({
                                "color": item.get("color"),
                                "size": item.get("size"),
                                "property_value_1": item.get("property_value_1"),
                                "property_value_2": item.get("property_value_2"),
                                "property_value_3": item.get("property_value_3"),
                                "property_value_4": item.get("property_value_4"),
                            })
                        
                        filtered_items.append(product_data)
                    result = {
                        "total": data.get("total"),
                        "items": filtered_items
                    }
                    return self.create_text_message(f"Product list: {result}")
                else:
                    return self.create_text_message(f"Failed to get product list: {response_data}")
            else:
                return self.create_text_message(
                    f"Failed to get product list, status code: {res.status_code}, response: {res.text}"
                )
        except httpx.HTTPError as e:
            return self.create_text_message(f"Failed to get product list. {e}")
