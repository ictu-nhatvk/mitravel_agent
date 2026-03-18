from typing import Any
import requests
import json

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class GetSalesStatsTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]) -> ToolInvokeMessage:
        # 1. Get configuration from user input
        base_url = tool_parameters.get('url', '').rstrip('/')
        db = tool_parameters.get('db')
        password = tool_parameters.get('password')

        try:
            uid = int(tool_parameters.get('uid'))
            company_id = int(tool_parameters.get('company_id'))
        except (ValueError, TypeError):
            return self.create_text_message("Error: UID and Company ID must be numbers.")

        # Validate required fields
        if not base_url or not db or not password:
            return self.create_text_message("Configuration Error: URL, Database, and Password are required.")

        # 2. Get date parameters from LLM
        start_date = tool_parameters.get('start_date')
        end_date = tool_parameters.get('end_date')

        if not start_date or not end_date:
            return self.create_text_message("Error: Start date and end date are required.")

        # 3. Build Request
        url = f"{base_url}/jsonrpc"
        headers = {'Content-Type': 'application/json'}

        # Filter logic (Domain):
        # - State NOT in: Draft, Cancel, Sent (Only get confirmed orders)
        # - Date in range start -> end
        domain = [
            "&", "&",
            ["state", "not in", ["draft", "cancel", "sent"]],
            ["date", ">=", start_date],
            ["date", "<=", end_date]
        ]

        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": "object",
                "method": "execute_kw",
                "args": [
                    db, uid, password,
                    "sale.report",  # Report model (faster than sale.order)
                    "read_group",   # Standard method for sum/group by
                    [domain],       # Arg 1: domain wrapped in list
                    {
                        "fields": ["price_subtotal", "price_total"],
                        "groupby": ["currency_id"],
                        "context": {
                            "allowed_company_ids": [company_id],
                            "tz": "Asia/Saigon"
                        }
                    }
                ]
            },
            "id": 1
        }

        # 4. Call API
        try:
            response = requests.post(url, headers=headers, data=json.dumps(payload), timeout=15)
            response.raise_for_status()
            result_json = response.json()

            if "error" in result_json:
                error_msg = result_json['error'].get('data', {}).get('message', str(result_json['error']))
                return self.create_text_message(f"Odoo Error: {error_msg}")

            data = result_json.get("result", [])

            if not data:
                return self.create_text_message(f"No sales data found from {start_date} to {end_date}.")

            # Format result
            results = []
            for group in data:
                currency = group.get('currency_id', [None, 'N/A'])[1]
                results.append({
                    "currency": currency,
                    "orders": group.get('currency_id_count', 0),
                    "net_revenue": group.get('price_subtotal', 0),
                    "gross_revenue": group.get('price_total', 0)
                })

            return self.create_text_message(json.dumps({
                "period": f"{start_date} to {end_date}",
                "data": results
            }, ensure_ascii=False))

        except requests.exceptions.Timeout:
            return self.create_text_message("Connection Failed: Request timed out.")
        except requests.exceptions.RequestException as e:
            return self.create_text_message(f"Connection Failed: {str(e)}")
        except Exception as e:
            return self.create_text_message(f"Error: {str(e)}")
