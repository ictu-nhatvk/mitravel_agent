from typing import Any
import httpx

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool

class GetWardsTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]) -> ToolInvokeMessage:
        api_key = tool_parameters.get("api_key")
        province_id = tool_parameters.get("province_id")
        district_id = tool_parameters.get("district_id")
        if not api_key or not province_id or not district_id:
            return self.create_text_message("Missing required api_key, province_id, or district_id")

        url = f"https://api-v2.tuha.vn/api/zone/wards?province_id={province_id}&district_id={district_id}"
        try:
            res = httpx.get(url, headers={"Api-Key": api_key})
            res.raise_for_status()
            data = res.json()
            # Lọc chỉ lấy id, name
            wards = [
                {
                    "id": w.get("id"),
                    "name": w.get("name")
                }
                for w in data.get("data", [])
            ]
            return self.create_text_message(f"Wards: {wards}")
        except httpx.HTTPError as e:
            return self.create_text_message(f"HTTP error: {str(e)}")
        except Exception as e:
            return self.create_text_message(f"Error: {str(e)}")
