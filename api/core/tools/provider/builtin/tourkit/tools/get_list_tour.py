from typing import Union
import requests
import httpx
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetListTourTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]],) -> ToolInvokeMessage:
        
        api_key = tool_parameters.get("api_key")
        if not (api_key):
            return self.create_text_message("Missing apikey required parameters")
        domain_crm = tool_parameters.get("domain_crm")
        keyword = tool_parameters.get("keyword")
        sortby = tool_parameters.get("sortby")
        pageindex = tool_parameters.get("pageindex")
        pagesize = tool_parameters.get("pagesize")
        startdateci = tool_parameters.get("startdateci")
        enddateci = tool_parameters.get("enddateci")
        startdateco = tool_parameters.get("startdateco")
        enddateco = tool_parameters.get("enddateco")
        marketid = tool_parameters.get("marketid")
                                            
        url = f"https://{domain_crm}/api/Ticket/ListTourSample"
        
        header = {"Content-Type": "application/json","api-key": api_key}
        body = {
            "keyword": keyword,
            "sortby": sortby,
            "pageIndex": pageindex,
            "pageSize": pagesize,
            "startDateCI": startdateci,
            "endDateCI": enddateci,
            "startDateCO": startdateco,
            "endDateCO": enddateco,
            "marketId": marketid,
        }
        
        try:
            response = requests.get(url, headers=header, json=body)
            actions = response.json()
        except requests.exceptions.RequestException as e:
            return self.create_text_message("Failed to retrieve board actions")

        # list_product = 
        return self.create_text_message(text=f"Actions for get list product return {actions}")