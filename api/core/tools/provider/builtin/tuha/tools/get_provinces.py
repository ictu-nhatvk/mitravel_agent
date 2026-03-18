from typing import Any
import httpx

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool

class GetProvincesTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]) -> ToolInvokeMessage:
        api_key = tool_parameters.get("api_key")
        if not api_key:
            return self.create_text_message("Missing required api_key")

        url = "https://api-v2.tuha.vn/api/zone/provinces"
        try:
            res = httpx.get(url, headers={"Api-Key": api_key})
            res.raise_for_status()
            data = res.json()
            # Lọc chỉ lấy id, name
            provinces = [
                {
                    "id": p.get("id"),
                    "name": p.get("name")
                }
                for p in data.get("data", [])
            ]
            return self.create_text_message(f"Provinces: {provinces}")
        except httpx.HTTPError as e:
            return self.create_text_message(f"HTTP error: {str(e)}")
        except Exception as e:
            return self.create_text_message(f"Error: {str(e)}")
