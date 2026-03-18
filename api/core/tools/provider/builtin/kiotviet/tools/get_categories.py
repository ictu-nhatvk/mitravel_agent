from typing import Union

import requests
import httpx
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetKiotVietCategories(BuiltinTool):
    """
    Tool for retrieving actions for a Trello board by its ID.
    """

    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]]) -> ToolInvokeMessage:
        
        # def getAccessToken (client_id: str, client_secret: str):
        #     url = f"https://id.kiotviet.vn/connect/token"
        #     header = {"Content-Type": "application/x-www-form-urlencoded"}
        #     body = {
        #         "scopes": "PublicApi.Access",
        #         "grant_type": "client_credentials",
        #         "client_id": client_id,
        #         "client_secret": client_secret
        #     }
        #     res = httpx.post(url, headers=header, json=body)   
        #     data = res.json
             
        #     return data.access_token

        retailer = tool_parameters.get("retailer")
        client_id = self.runtime.credentials.get("client_id")
        client_secret = self.runtime.credentials.get("client_secret")

        url1 = f"https://id.kiotviet.vn/connect/token"
        header1 = {"Content-Type": "application/x-www-form-urlencoded"}
        body1 = {
            "scopes": "PublicApi.Access",
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret
        }
        try:
            response = httpx.post(url1, data=body1, headers=header1)
            response.raise_for_status()  # Raises an HTTPError for bad responses
            data=response.json()
        except httpx.HTTPError as e:
            if response.status_code == 401:
                print("error")
        except httpx.RequestError as e:
            raise (f"Connection error while validating KiotViet credentials: {str(e)}")
        




        
        if not (retailer):
            return self.create_text_message("Missing retailer data")

        url = f"https://public.kiotapi.com/categories"
     
        header = {
            "Authorization": "Bearer " + data["access_token"],
            "Retailer": retailer
        }

        try:
            response = requests.get(url, headers=header)
            response.raise_for_status()
            actions = response.json()
        except requests.exceptions.RequestException as e:
            return self.create_text_message(f"Failed to retrieve categories actions {response.text}")

        # list_product = 
        return self.create_text_message(text=f"Actions for get list product return {actions}")

