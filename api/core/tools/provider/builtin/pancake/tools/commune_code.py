from typing import Union

import requests

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetCommuneCode(BuiltinTool):


    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:
        district_id = tool_parameters.get('district_id')
        commune_url = "https://pos.pages.fm/api/v1/geo/communes"
        
        params = {
            "district_id": district_id
        }

        try:
          
            commune_fetch = requests.get(commune_url, params=params)
            commune_fetch.raise_for_status()
            commune_id_list =commune_fetch.json()


        except requests.exceptions.RequestException as e:
            return self.create_text_message(f"Failed to retrieve list id: {str(e)}")

        # list_product = 
        return self.create_text_message(text=f"Actions for get list product return commune_id_list: {commune_id_list}")

