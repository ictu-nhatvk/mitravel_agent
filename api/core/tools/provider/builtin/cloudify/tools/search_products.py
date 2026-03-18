from typing import Union

import requests
import json

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class SearchProductsTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:
        dbname = tool_parameters.get("dbname")
        if not dbname:
            return self.create_text_message('Invalid parameter dbname')
        session_id = tool_parameters.get("session_id")
        if not session_id:
            return self.create_text_message('Invalid parameter session_id')
        ten = tool_parameters.get("ten")
        if not ten:
            return self.create_text_message('Invalid parameter ten')

        url = f"https://{dbname}.cloudify.vn/rest_api/private/danhmucvattuhanghoa/search"
        headers = {
            "Content-Type": "application/json",
            "Cookie": session_id,
        }
        payload = json.dumps({
            'TEN': ten
        })

        try:
            response = requests.post(url, headers=headers, data=payload)
            response.raise_for_status()
            actions = response.json()
        except requests.exceptions.RequestException as e:
            return self.create_text_message(f"Failed to retrieve product list: {str(e)}")
        except Exception as e:
            return self.create_text_message(f"Error parsing response: {str(e)}")

        # Nếu response trả về danh sách sản phẩm trong trường 'data', lấy ra:
        list_product = actions.get("data", actions)  # fallback nếu không có 'data'

        return self.create_text_message(text=f"List product for '{ten}': {list_product}")
