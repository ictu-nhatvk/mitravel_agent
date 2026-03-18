from typing import Union
import requests
import httpx
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class CreateTicketTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Union[str, int, bool]],) -> ToolInvokeMessage:
        
        api_key = tool_parameters.get("api_key")
        if not (api_key):
            return self.create_text_message("Missing apikey required parameters")
        domain_crm = tool_parameters.get("domain_crm")
        tenkh = tool_parameters.get("tenkh")
        sodienthoaikh = tool_parameters.get("sodienthoaikh")
        emailkh = tool_parameters.get("emailkh")
        diachikh = tool_parameters.get("diachikh")
        soluong = tool_parameters.get("soluong")
        quantitychild = tool_parameters.get("quantitychild")
        quantitybaby = tool_parameters.get("quantitybaby")
        gia = tool_parameters.get("gia")
        giachild = tool_parameters.get("giachild")
        giababy = tool_parameters.get("giababy")
        tenphieu = tool_parameters.get("tenphieu")
        noidungphieu = tool_parameters.get("noidungphieu")
                                            
        url = f"https://{domain_crm}/api/Ticket/CreateTicket"
        
        header = {"Content-Type": "application/json","api-key": api_key}
        body = {
            "TenKH": tenkh,
            "SoDienThoaiKH": sodienthoaikh,
            "EmailKH": emailkh,
            "DiaChiKH": diachikh,
            "SoLuong": soluong,
            "QuantityChild": quantitychild,
            "QuantityBaby": quantitybaby,
            "Gia": gia,
            "GiaChild": giachild,
            "GiaBaby": giababy,
            "TenPhieu": tenphieu,
            "NoiDungPhieu": noidungphieu,
        }
        
        try:
            res = httpx.post(url, headers=header, json=body )
            if res.is_success:
                return self.create_text_message(f"Create ticket succesfully with userid is {tenkh} and tenphieu is {tenphieu}")
            else:
                return self.create_text_message(
                    f"Failed to create receive information, \
                        status code: {res.status_code}, response: {res.text}"
                )
        except Exception as e:
            return self.create_text_message("Failed to create receive information. {}".format(e))