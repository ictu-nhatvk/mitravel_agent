from typing import Union

import requests

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetProvinceCode(BuiltinTool):


    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:

        province_url = f"https://pos.pages.fm/api/v1/geo/provinces"
        district_url = "https://pos.pages.fm/api/v1/geo/districts"
        commune_url = "https://pos.pages.fm/api/v1/geo/communes"
        try:
            province_fetch = requests.get(province_url)
            province_fetch.raise_for_status()
            province_id_list = province_fetch.json()

            # district_fetch = requests.get(district_url)
            # district_fetch.raise_for_status()
            # district_id_list = district_fetch.json()

            # commune_fetch = requests.get(commune_url)
            # commune_fetch.raise_for_status()
            # commune_id_list =commune_fetch.json()


        except requests.exceptions.RequestException as e:
            return self.create_text_message(f"Failed to retrieve list id: {str(e)}")

        # list_product = 
        return self.create_text_message(text=f"Actions for get list product return province_id_list: {province_id_list}")

