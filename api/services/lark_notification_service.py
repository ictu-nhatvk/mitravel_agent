# api/services/lark_notification_service.py

import requests
import json
from flask import current_app
import logging

class LarkNotificationService:
    @staticmethod
    def send_message(message_json: dict):
        """Hàm gửi Payload JSON tới Lark Webhook."""
        webhook_url = current_app.config["LARK_WEBHOOK_URL"] 
        logging.warning("LARK_WEBHOOK_URL not provided")
        if not webhook_url:
            return

        headers = {"Content-Type": "application/json"}
        payload = json.dumps(message_json)
        
        # Thêm logic xử lý lỗi (try...except) và kiểm tra mã lỗi của Lark (code: 0 là thành công)
        try:
            response = requests.post(webhook_url, headers=headers, data=payload, timeout=5)
            # Log kết quả phản hồi
            if response.status_code != 200 or response.json().get('code') != 0:
                logging.error(f"Failed to send message to Lark: {response.text}")
            
        except requests.exceptions.RequestException as e:
            logging.exception(f"Connection error while sending to Lark: {e}")
