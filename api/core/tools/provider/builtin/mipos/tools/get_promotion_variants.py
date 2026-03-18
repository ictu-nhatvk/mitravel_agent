from typing import Union

import requests

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetPromotionVariantsTool(BuiltinTool):

    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:
        api_key = tool_parameters.get("api_key")
        if not api_key:
            return self.create_text_message('API key is required')

        promotion_id = tool_parameters.get("promotionId")
        if not promotion_id:
            return self.create_text_message('Promotion ID is required')

        url = f"https://pos-api.miagent.io/api/promotions/{promotion_id}/variants"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        
        params = {}
        if "search" in tool_parameters:
            params["search"] = tool_parameters["search"]
        if "page" in tool_parameters:
             params["page"] = tool_parameters["page"]
        if "limit" in tool_parameters:
             params["limit"] = tool_parameters["limit"]

        try:
            response = requests.get(url, headers=headers, params=params)
            if response.status_code >= 400:
                error_detail = response.text
                return self.create_text_message(f"Failed to get promotion variants: {response.status_code} - {error_detail}")
            result = response.json()
            
        except requests.exceptions.RequestException as e:
            return self.create_text_message(f"Failed to get promotion variants: {str(e)}")
        except Exception as e:
            return self.create_text_message(f"Error parsing response: {str(e)}")

        return self.create_text_message(text=f"Promotion variants: {result}")
