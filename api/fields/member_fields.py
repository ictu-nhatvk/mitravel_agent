from flask_restful import fields

from libs.helper import TimestampField
from models.account import AccountRole

# Custom field để serialize enum thành value
class EnumValueField(fields.Raw):
    def format(self, value):
        if value is None:
            return None
        if isinstance(value, AccountRole):
            return value.value
        # Nếu đã là string, trả về luôn
        return str(value)

simple_account_fields = {
    'id': fields.String,
    'name': fields.String,
    'email': fields.String
}

account_fields = {
    'id': fields.String,
    'name': fields.String,
    'avatar': fields.String,
    'email': fields.String,
    'is_password_set': fields.Boolean,
    'interface_language': fields.String,
    'interface_theme': fields.String,
    'timezone': fields.String,
    'last_login_at': TimestampField,
    'last_login_ip': fields.String,
    'created_at': TimestampField,
    'end_date': fields.String,
    'phone_number': fields.String,
    'role': EnumValueField,
}
admin_account_fields = {
    'id': fields.String,
    'name': fields.String,
    'avatar': fields.String,
    'email': fields.String,
    'is_password_set': fields.Boolean,
    'interface_language': fields.String,
    'interface_theme': fields.String,
    'timezone': fields.String,
    'last_login_at': TimestampField,
    'last_login_ip': fields.String,
    'created_at': TimestampField,
    'role': EnumValueField,
    'tenant_id': fields.String,
    'end_date': fields.String,
    'phone_number': fields.String,
}
account_with_role_fields = {
    'id': fields.String,
    'name': fields.String,
    'avatar': fields.String,
    'email': fields.String,
    'last_login_at': TimestampField,
    'last_active_at': TimestampField,
    'created_at': TimestampField,
    'role': fields.String(attribute='workspace_role'),  # Workspace role from TenantAccountJoin
    'status': fields.String,
}

account_with_role_list_fields = {
    'accounts': fields.List(fields.Nested(account_with_role_fields))
}
