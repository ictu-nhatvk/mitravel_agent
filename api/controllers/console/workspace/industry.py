from flask_login import current_user
from flask_restful import Resource, fields, marshal_with, reqparse
from flask import request
from controllers.console import api
from controllers.console.setup import setup_required
from controllers.console.wraps import account_initialization_required
from fields.industry_fields import industry_fields, tenant_industry_fields
from libs.login import login_required
from models.industry import Industry
from services.industry_service import IndustryService

industry_list_fields = {
    'data': fields.List(fields.Nested(industry_fields)),
}

tenant_industry_list_fields = {
    'data': fields.List(fields.Nested(tenant_industry_fields)),
}


class IndustryListApi(Resource):
    """Lấy danh sách tất cả industries"""
    
    @setup_required
    @login_required
    @account_initialization_required
    @marshal_with(industry_list_fields)
    def get(self):
        industries = IndustryService.get_all_industries()
        return {'data': industries}, 200


class TenantIndustryApi(Resource):
    """Lấy và cập nhật industries của tenant hiện tại"""
    
    @setup_required
    @login_required
    @account_initialization_required
    @marshal_with(tenant_industry_list_fields)
    def get(self):
        tenant_id = current_user.current_tenant_id
        tenant_industries = IndustryService.get_tenant_industries(tenant_id)
        return {
            'data': [{
                'industry_id': str(tij.industry_id),
                'industry_name_i18n': tij.industry.name_i18n if tij.industry else {},
            } for tij in tenant_industries]
        }, 200
    
    @setup_required
    @login_required
    @account_initialization_required
    def post(self):
        parser = reqparse.RequestParser()
        parser.add_argument('industry_ids', type=list[str], required=True, help='Industry IDs is required.', location='json')

        args = parser.parse_args()

        tenant_id = current_user.current_tenant_id

        # Parse industry_ids from request.json to ensure it's a list
        industry_ids = args['industry_ids']
        if not isinstance(industry_ids, list):
            raise ValueError("industry_ids must be a list")

        IndustryService.update_tenant_industries(
            tenant_id=tenant_id,
            industry_ids=industry_ids
        )

        return {'result': 'success'}, 200


api.add_resource(IndustryListApi, '/industries')
api.add_resource(TenantIndustryApi, '/workspaces/current/industries')

