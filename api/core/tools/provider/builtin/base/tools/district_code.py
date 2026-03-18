from typing import Union

import requests

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetDistrictCode(BuiltinTool):


    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:
        province_id = tool_parameters.get("province_id")
        district_url = "https://pos.pages.fm/api/v1/geo/districts"
        param = {
            'province_id': province_id 
        }
        try:
            district_fetch = requests.get(district_url, params=param)
            district_fetch.raise_for_status()
            district_id_list = district_fetch.json()

        except requests.exceptions.RequestException as e:
            return self.create_text_message(f"Failed to retrieve list id: {str(e)}")

        # list_product = 
        return self.create_text_message(text=f"Actions for get list product return district_id_list: {district_id_list}")

