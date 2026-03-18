from typing import Dict, Any

class LarkPayloadUtils:
    @staticmethod
    def build_user_registration_card(
        email: str, 
        username: str, 
        phone_number: str, 
        password: str,
        referer: str,
    ) -> Dict[str, Any]:
        """Tạo payload JSON (Message Card) cho sự kiện đăng ký người dùng."""
        referer_content = f"**Nền tảng:** {referer}"
        email_content = f"**Email:** {email}"
        username_content = f"**Tên Người Dùng:** {username}"
        phone_content = f"**Số Điện Thoại:** {phone_number}"
        password_content = f"**Mật Khẩu (Tạm):** `{password}`"

        return {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": { "tag": "plain_text", "content": "🎉 Thông Báo: Đăng Ký Người Dùng Mới" },
                    "template": "blue"
                },
                "elements": [
                    { "tag": "div", "text": { "tag": "lark_md", "content": referer_content } },
                    { "tag": "div", "text": { "tag": "lark_md", "content": email_content } },
                    { "tag": "div", "text": { "tag": "lark_md", "content": username_content } },
                    {"tag": "hr"},
                    { "tag": "div", "text": { "tag": "lark_md", "content": phone_content } },
                    {
                        "tag": "note",
                        "elements": [{ "tag": "lark_md", "content": password_content }]
                    },
                    {
                        "tag": "action",
                        "actions": [
                            {
                                "tag": "button",
                                "text": { "tag": "plain_text", "content": "Xem Chi Tiết Tài Khoản" },
                                "type": "default",
                                "url": "https://cloud.chatx.vn/signin"
                            }
                        ]
                    }
                ]
            }
        }
