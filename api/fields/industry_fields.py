from flask_restful import fields
from libs.helper import TimestampField

industry_fields = {
    'id': fields.String,
    'name_i18n': fields.Raw(attribute='name_i18n'),
    'created_at': TimestampField,
    'updated_at': TimestampField,
}

tenant_industry_fields = {
    'industry_id': fields.String,
    'industry_name_i18n': fields.Raw,
}

