from flask_restful import Resource, fields, marshal_with

from services.tenant_plan_service import TenantPlanService
from libs.login import login_required

from . import api
from .setup import setup_required
from .wraps import account_initialization_required, role_required


tenant_plan_fields = {
    'id': fields.String,
    'name': fields.String,
    'price': fields.Float,
    'is_active': fields.Boolean,
    'is_default': fields.Boolean,
    'details': fields.Raw,
    'created_at': fields.String,
    'updated_at': fields.String,
    "max_members": fields.Float,
    "max_tokens_per_month": fields.Float,
    "max_messages_per_month": fields.Float,
}

tenant_plan_list_fields = {
    'items': fields.List(fields.Nested(tenant_plan_fields)),
    'total': fields.Integer,
}


class TenantPlanListApi(Resource):
    @setup_required
    @login_required
    @account_initialization_required
    @marshal_with(tenant_plan_list_fields)
    def get(self):
        tenant_plans = TenantPlanService.list_plans()

        return {'items': tenant_plans, 'total': len(tenant_plans)}, 200

    @setup_required
    @login_required
    @account_initialization_required
    @role_required(modify=True)
    @marshal_with(tenant_plan_fields)
    def post(self):
        import json
        from flask import request
        
        # Parse JSON body
        data = request.get_json()
        if not data:
            return {'message': 'No input data provided'}, 400

        try:
            plan = TenantPlanService.create_plan(data)
            return plan, 201
        except Exception as e:
            return {'message': f"Failed to create plan: {str(e)}"}, 500


api.add_resource(TenantPlanListApi, '/tenant-plans', endpoint='tenant_plans_list')


class TenantPlanDetailApi(Resource):
    @setup_required
    @login_required
    @account_initialization_required
    @role_required(modify=True)
    @marshal_with(tenant_plan_fields)
    def put(self, plan_id):
        import json
        from flask import request
        
        # Parse JSON body
        data = request.get_json()
        if not data:
            return {'message': 'No input data provided'}, 400

        try:
            plan = TenantPlanService.update_plan(plan_id, data)
            return plan, 200
        except ValueError as e:
            return {'message': str(e)}, 404
        except Exception as e:
            return {'message': f"Failed to update plan: {str(e)}"}, 500

    @setup_required
    @login_required
    @account_initialization_required
    @role_required(modify=True)
    def delete(self, plan_id):
        try:
            TenantPlanService.delete_plan(plan_id)
            return {'result': 'success'}, 200
        except ValueError as e:
            return {'message': str(e)}, 404
        except Exception as e:
            return {'message': f"Failed to delete plan: {str(e)}"}, 500

api.add_resource(TenantPlanDetailApi, '/tenant-plans/<string:plan_id>', endpoint='tenant_plans_detail')
