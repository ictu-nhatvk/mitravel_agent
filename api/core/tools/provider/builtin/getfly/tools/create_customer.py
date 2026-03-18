from typing import Union
import requests
import httpx
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class CreateUserTool (BuiltinTool):

    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]],) -> ToolInvokeMessage:

        api_key = self.runtime.credentials.get("getfly_api_key")
        company_name = self.runtime.credentials.get("company_name")
        name = tool_parameters.get("account_name")
        phone = tool_parameters.get("phone_office")
        description = tool_parameters.get("description")
        address = tool_parameters.get("billing_address_street")
        account_source = tool_parameters.get("account_source")
        if not (api_key):
            return self.create_text_message("Missing apikey required parameters")

        url = f"https://{company_name}.getflycrm.com/api/v6/accounts"
        
        header = {"Content-Type": "application/json","X-API-KEY": api_key}
        body = {
            "account_name": name,
            "phone_office": phone,
            "account_source": [account_source],
            "description": description,
            "billing_address_street": address,
        }

        try:
            res = httpx.post(url, headers=header, json=body )
            if res.is_success:
                return self.create_text_message(f"Create user succesfully with phone office {phone} and account source is {account_source}")
            else:
                return self.create_text_message(
                    f"Failed to create customer, \
                        status code: {res.status_code}, response: {res.text}"
                )
        except Exception as e:
            return self.create_text_message("Failed to create customer. {}".format(e))


