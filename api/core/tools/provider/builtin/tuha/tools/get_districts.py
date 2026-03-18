from typing import Any
import httpx

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool

class GetDistrictsTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]) -> ToolInvokeMessage:
        api_key = tool_parameters.get("api_key")
        province_id = tool_parameters.get("province_id")
        if not api_key or not province_id:
            return self.create_text_message("Missing required api_key or province_id")

        url = f"https://api-v2.tuha.vn/api/zone/districts?province_id={province_id}"
        try:
            res = httpx.get(url, headers={"Api-Key": api_key})
            res.raise_for_status()
            data = res.json()
            # Lọc chỉ lấy id, name (bỏ province_id)
            districts = [
                {
                    "id": d.get("id"),
                    "name": d.get("name")
                }
                for d in data.get("data", [])
            ]
            return self.create_text_message(f"Districts: {districts}")
        except httpx.HTTPError as e:
            return self.create_text_message(f"HTTP error: {str(e)}")
        except Exception as e:
            return self.create_text_message(f"Error: {str(e)}")
