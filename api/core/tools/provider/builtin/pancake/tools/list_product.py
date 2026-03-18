from typing import Any, Union
import httpx
import json

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool

class ListProductTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]) -> ToolInvokeMessage:
        # api_key = self.runtime.credentials.get('pancake_api_key')
        api_key = tool_parameters.get("api_key")
        search = tool_parameters.get("search")
        shopId = tool_parameters.get("shopId")
        view = tool_parameters.get("view", "detail")

        if not (api_key and shopId):
            return self.create_text_message("Missing required api_key or shopId")

        url = f"https://pos.pages.fm/api/v1/shops/{shopId}/products/variations"
        params = {
            "api_key": api_key,
            "search": search,
        }

        try:
            res = httpx.get(url, params=params)
            res.raise_for_status()  # Raise an exception for 4xx/5xx status codes

            if res.status_code == 200:
                data = res.json()
                if isinstance(data, list):
                    filtered_data = [self._filter_product_fields(p, view) for p in data]
                    return self.create_text_message(json.dumps(filtered_data, ensure_ascii=False))
                elif isinstance(data, dict) and "data" in data and isinstance(data["data"], list):
                    filtered_data = [self._filter_product_fields(p, view) for p in data["data"]]
                    return self.create_text_message(json.dumps(filtered_data, ensure_ascii=False))
                
                return self.create_text_message(json.dumps(data, ensure_ascii=False))
            else:
                return self.create_text_message(
                    json.dumps({"error": f"Failed to get list product, status code: {res.status_code}", "response": res.text}, ensure_ascii=False)
                )
        except httpx.HTTPError as e:
            return self.create_text_message(json.dumps({"error": f"Failed to get list product. {e}"}, ensure_ascii=False))

    def _filter_product_fields(self, product: dict[str, Any], view: str = "detail") -> dict[str, Any]:
        result = {
            "id": product.get("id"),
            "retail_price": product.get("retail_price"),
            "retail_price_after_discount": product.get("retail_price_after_discount"),
            "remain_quantity": product.get("remain_quantity"),
            "images": product.get("images", []),
            "videos": product.get("videos"),
        }
        
        # Flatten product info (Basic name)
        product_info = product.get("product", {})
        if product_info:
            result["product_name"] = product_info.get("name")
        
        if view == "detail":
            variations_warehouses = product.get("variations_warehouses") or []
            filtered_warehouses = [{"warehouse_id": w.get("warehouse_id")} for w in variations_warehouses if w.get("warehouse_id")]
            
            result.update({
                "fields": product.get("fields", []),
                "variations_warehouses": filtered_warehouses
            })
            
            if product_info:
                result["product_description"] = product_info.get("note_product")
                
                # Handle list of categories
                categories = product_info.get("categories", [])
                if categories:
                    result["category_names"] = [c.get("name") for c in categories]
            
        return result