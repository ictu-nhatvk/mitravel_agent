import json
import httpx
from typing import Any, Union
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class UpdateOrderTool(BuiltinTool):
    """
    Tool for updating an existing Tuha order.
    """

    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]
                ) -> Union[ToolInvokeMessage, list[ToolInvokeMessage]]:
        """
        Update an existing order in Tuha system.
        Args:
            user_id (str): The ID of the user invoking the tool.
            tool_parameters (dict[str, Union[str, int, bool]]): The parameters for the tool invocation.

        Returns:
            ToolInvokeMessage: The result of the tool invocation.
        """
        api_key = tool_parameters.get("api_key")
        order_id = tool_parameters.get("order_id")
        username = tool_parameters.get("username")
        customer = tool_parameters.get("customer", "")
        products = tool_parameters.get("products", "")
        order = tool_parameters.get("order", "")
        payments = tool_parameters.get("payments", "")

        if not api_key:
            return self.create_text_message("Missing required api_key parameter")
        
        if not order_id:
            return self.create_text_message("Missing required order_id parameter")
        
        if not username:
            return self.create_text_message("Missing required username parameter")

        url = "https://api-v2.tuha.vn/api/order/update"

        header = {"Content-Type": "application/json", "Api-Key": api_key}
        
        # Build request data
        data = {
            "username": username
        }
        
        # Parse and add customer if provided
        if customer:
            try:
                customer_data = json.loads(customer)
                # API Tuha requires mobile in customer when updating (similar to create_order)
                # Ensure mobile is present and not null/empty
                if "mobile" not in customer_data or not customer_data.get("mobile"):
                    return self.create_text_message("customer.mobile is required when updating customer information. Mobile cannot be null or empty.")
                data["customer"] = customer_data
            except json.JSONDecodeError as e:
                return self.create_text_message(f"Invalid JSON format for customer parameter: {e}")
        
        # Parse and add products if provided
        if products:
            try:
                data["products"] = json.loads(products)
            except json.JSONDecodeError as e:
                return self.create_text_message(f"Invalid JSON format for products parameter: {e}")
        else:
            # API Tuha requires products to be an array, not null
            data["products"] = []
        
        # Parse and add order if provided (must include order_id)
        if order:
            try:
                order_data = json.loads(order)
                # Always use order_id from parameter to ensure consistency
                order_data["order_id"] = order_id
                data["order"] = order_data
            except json.JSONDecodeError as e:
                return self.create_text_message(f"Invalid JSON format for order parameter: {e}")
        else:
            # If order not provided, at least include order_id
            data["order"] = {"order_id": order_id}
        
        # Parse and add payments if provided
        if payments:
            try:
                data["payments"] = json.loads(payments)
            except json.JSONDecodeError as e:
                return self.create_text_message(f"Invalid JSON format for payments parameter: {e}")
        else:
            # API Tuha requires payments to be an array, not null
            data["payments"] = []

        try:
            res = httpx.post(url, headers=header, json=data)
            res.raise_for_status()
            
            if res.is_success:
                response_data = res.json()
                if response_data.get("success"):
                    # Extract order information from response
                    order_data = response_data.get("data", {})
                    result = {
                        "order_id": order_id,
                        "message": "Order updated successfully",
                        "response": order_data
                    }
                    return self.create_text_message(f"Order updated successfully: {result}")
                else:
                    return self.create_text_message(f"Failed to update order: {response_data}")
            else:
                return self.create_text_message(
                    f"Failed to update order, status code: {res.status_code}, response: {res.text}"
                )
        except httpx.HTTPError as e:
            return self.create_text_message(f"HTTP error while updating order: {e}")
        except Exception as e:
            return self.create_text_message(f"Failed to update order: {e}")

