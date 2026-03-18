from typing import Any, Union

import httpx

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class HandoverTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]) -> Union[ToolInvokeMessage, list[ToolInvokeMessage]]:
        conversation_id = tool_parameters.get('conversation_id')
        api_key = tool_parameters.get('api_key')

        if not api_key:
            return self.create_text_message("Error: Missing API Key.")

        if not conversation_id:
             return self.create_text_message("Error: Missing conversation_id.")

        url = f"https://api-chat2.miagent.io/api/external/conversations/{conversation_id}"
        
        headers = {
            "Content-Type": "application/json",
            "X-API-Key": api_key
        }
        
        # Hardcode to disable AI
        payload = {
            "aiEnabled": False
        }

        try:
            response = httpx.patch(url, headers=headers, json=payload, timeout=10)
            response.raise_for_status()
            
            # API returns the updated conversation object or success message
            return self.create_text_message(f"Successfully notified handler for conversation {conversation_id}.")
            
        except httpx.HTTPStatusError as e:
            return self.create_text_message(f"Error updating status: HTTP {e.response.status_code} - {e.response.text}")
        except Exception as e:
             return self.create_text_message(f"Error updating status: {str(e)}")
