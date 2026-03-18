from typing import Any, Union
import json
import httpx
import random

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool

class CreateOrderTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]) -> ToolInvokeMessage:
        access_token = tool_parameters.get("access_token")
        if not access_token:
            return self.create_text_message('Invalid parameter access_token. '
                                            'Regarding information about security details,'
                                            'please refer to the Nhanh docs:'
                                            'https://apidocs.nhanh.vn/#doi-access-token')
        app_id = tool_parameters.get("app_id")
        business_id = tool_parameters.get("business_id")
        customer_name = tool_parameters.get("customer_name")
        customer_mobile = tool_parameters.get("customer_mobile")
        customer_address = tool_parameters.get("customer_address")
        product_list = tool_parameters.get("product_list", "")
        shipping_fee = tool_parameters.get("shipping_fee")

        url = "https://open.nhanh.vn/api/order/add"

        # Kiểm tra và xử lý product_list trước khi chuyển đổi thành JSON
        try:
            product_list_json = json.loads(product_list)
        except json.JSONDecodeError:
            # Xử lý trường hợp product_list không phải là JSON hợp lệ
            return self.create_text_message('Invalid JSON format for product_list')
            
        # Xây dựng payload đúng dạng multipart/form-data, với trường 'data' là chuỗi JSON
        form_data = {
            'version': '2.0',
            'appId': app_id,
            'businessId': business_id,
            'accessToken': access_token,
            'data': json.dumps({
                "id": random.getrandbits(128),
                "customerName": customer_name,
                "customerMobile": customer_mobile,
                "customerAddress": customer_address,
                "productList": product_list_json,
                "customerShipFee": shipping_fee,
            })
        }

        try:
            # Gửi POST request với multipart/form-data
            res = httpx.post(url, data=form_data)
            if res.is_success:
                return self.create_text_message(f"Create order succesfully for {customer_name} to {customer_address} with shipping fee is {shipping_fee}, status code: {res.status_code}, response: {res.text}")
            else:
                return self.create_text_message(
                    f"Failed to create order, \
                        status code: {res.status_code}, response: {res.text}"
                )
        except Exception as e:
            return self.create_text_message("Failed to create order. {}".format(e))
