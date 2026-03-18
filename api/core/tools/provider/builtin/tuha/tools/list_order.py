from typing import Any
import httpx

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetOrderByPhoneActionsTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]) -> ToolInvokeMessage:
        api_key = tool_parameters.get("api_key")
        mobile = tool_parameters.get("mobile", "")
        order_id = tool_parameters.get("order_id", "")
        postal_code = tool_parameters.get("postal_code", "")
        limit = tool_parameters.get("limit", 10)

        if not api_key:
            return self.create_text_message("Missing required api_key")

        url = "https://api-v2.tuha.vn/api/miagent/order/list"
        params = {
            "limit": limit,
            "mobile": mobile,
            "order_id": order_id,
            "postal_code": postal_code,
        }

        try:
            res = httpx.get(url, params=params, headers={"Api-Key": api_key})
            res.raise_for_status()

            if res.status_code == 200:
                data = res.json()
                return self.create_text_message(f"Order list result: {data}")
            else:
                return self.create_text_message(
                    f"Failed to get order list, status code: {res.status_code}, response: {res.text}"
                )
        except httpx.HTTPError as e:
            return self.create_text_message(f"Failed to get order list. {e}")