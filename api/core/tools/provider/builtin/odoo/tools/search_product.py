from typing import Any
import requests
import json

from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool


class SearchProductTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]) -> ToolInvokeMessage:
        # --- 1. GET CONFIGURATION FROM USER INPUT ---
        base_url = tool_parameters.get('url', '').rstrip('/')
        db = tool_parameters.get('db')
        password = tool_parameters.get('password')

        # Convert IDs to integers (JSON-RPC requires numbers)
        try:
            uid = int(tool_parameters.get('uid'))
            company_id = int(tool_parameters.get('company_id'))
        except (ValueError, TypeError):
            return self.create_text_message("Configuration Error: User ID and Company ID must be numbers.")

        # Validate required fields
        if not base_url or not db or not password:
            return self.create_text_message("Configuration Error: URL, Database, and Password are required.")

        # --- 2. GET PARAMETERS FROM LLM ---
        keyword = tool_parameters.get('keyword', '')
        limit = tool_parameters.get('limit', 5)

        # --- 3. PREPARE REQUEST ---
        url = f"{base_url}/jsonrpc"
        headers = {'Content-Type': 'application/json'}

        # Search logic (Domain): Search by Name OR Code OR Barcode
        domain = [
            "|", "|", "|",
            ["default_code", "ilike", keyword],
            ["product_variant_ids.default_code", "ilike", keyword],
            ["name", "ilike", keyword],
            ["barcode", "ilike", keyword]
        ]

        # Fields to retrieve
        specification = {
            "name": {},
            "default_code": {},
            "list_price": {},
            "qty_available": {},
            "uom_id": {"fields": {"display_name": {}}},
            "currency_id": {"fields": {"display_name": {}}},
            "image_128": {}  # Get this field to check if image exists
        }

        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": "object",
                "method": "execute_kw",
                "args": [
                    db, uid, password,
                    "product.template", "web_search_read", [],
                    {
                        "specification": specification,
                        "offset": 0,
                        "limit": limit,
                        "order": "id desc",  # Get newest products first
                        "context": {
                            "bin_size": True,  # IMPORTANT: Only get image size, not base64
                            "allowed_company_ids": [company_id]  # Filter by company
                        },
                        "domain": domain
                    }
                ]
            },
            "id": 1
        }

        # --- 4. CALL API & PROCESS RESULTS ---
        try:
            response = requests.post(url, headers=headers, data=json.dumps(payload), timeout=15)
            response.raise_for_status()
            result_json = response.json()

            if "error" in result_json:
                error_msg = result_json['error'].get('data', {}).get('message', str(result_json['error']))
                return self.create_text_message(f"Odoo Error: {error_msg}")

            # Get records list
            records = result_json.get("result", {}).get("records", [])

            # Clean data and create image links
            cleaned_data = []
            for item in records:
                p_id = item.get("id")

                # Image URL logic
                # If image_128 is False or "0 B" then no image exists
                image_val = item.get("image_128")
                has_image = image_val and image_val != "0 B"

                image_url = f"{base_url}/web/image/product.template/{p_id}/image_1920" if has_image else None

                cleaned_data.append({
                    "ID": p_id,
                    "Name": item.get("name"),
                    "Code": item.get("default_code") or "N/A",
                    "Price": f"{item.get('list_price')} {item.get('currency_id', {}).get('display_name', '')}",
                    "Stock": f"{item.get('qty_available')} {item.get('uom_id', {}).get('display_name', '')}",
                    "Image URL": image_url
                })

            if not cleaned_data:
                return self.create_text_message(f"No products found for keyword: '{keyword}'")

            return self.create_text_message(json.dumps(cleaned_data, ensure_ascii=False))

        except requests.exceptions.Timeout:
            return self.create_text_message("Connection Failed: Request timed out.")
        except requests.exceptions.RequestException as e:
            return self.create_text_message(f"Connection Failed: {str(e)}")
        except Exception as e:
            return self.create_text_message(f"Error: {str(e)}")
