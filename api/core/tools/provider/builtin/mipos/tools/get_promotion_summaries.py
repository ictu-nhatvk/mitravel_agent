from typing import Union

import requests

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetPromotionSummariesTool(BuiltinTool):

    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:
        api_key = tool_parameters.get("api_key")
        if not api_key:
            return self.create_text_message('API key is required')

        shop_id = tool_parameters.get("shop_id")
        if not shop_id:
            return self.create_text_message('Shop ID is required')

        url = f"https://pos-api.miagent.io/api/shops/{shop_id}/promotions/summaries"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        try:
            response = requests.get(url, headers=headers)
            if response.status_code >= 400:
                error_detail = response.text
                return self.create_text_message(f"Failed to get promotion summaries: {response.status_code} - {error_detail}")
            result = response.json()
            
        except requests.exceptions.RequestException as e:
            return self.create_text_message(f"Failed to get promotion summaries: {str(e)}")
        except Exception as e:
            return self.create_text_message(f"Error parsing response: {str(e)}")

        return self.create_text_message(text=f"Promotion summaries: {result}")
