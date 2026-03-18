from flask import request
from flask_restful import Resource, reqparse, marshal_with
from flask_login import current_user

# Import Service
from services.admin.admin_account_service import AdminAccountService
from services.account_service import AccountService, RegisterService, TenantService

# Import validators
from libs.helper import email, str_len
from libs.password import valid_password

# Import database
from extensions.ext_database import db
from models.account import AccountRole

# Import các công cụ từ Console
from controllers.console import api
from controllers.console.setup import setup_required
from controllers.console.wraps import account_initialization_required, role_required

from fields.member_fields import account_with_role_list_fields
from models.account import Tenant


class AdminAccountListApi(Resource):
    @setup_required
    @account_initialization_required
    @role_required()
    def get(self):
        """Lấy danh sách Workspace Owners với thông tin quota"""
        page = request.args.get('page', default=1, type=int)
        limit = request.args.get('limit', default=20, type=int)
        keyword = request.args.get('keyword', default=None, type=str)
        sort_by = request.args.get('sort_by', default='created_at', type=str)
        sort_direction = request.args.get('sort_direction', default='desc', type=str)

        pagination = AdminAccountService.get_workspace_owners(
            operator=current_user,
            page=page,
            per_page=limit,
            keyword=keyword,
            sort_by=sort_by,
            sort_direction=sort_direction
        )

        # Format data using service method
        data = [
            AdminAccountService.format_workspace_owner_item(account, tenant, quota, usage)
            for account, tenant, quota, usage, _ in pagination.items
        ]

        return {
            'data': data,
            'page': page,
            'limit': limit,
            'total': pagination.total,
            'has_more': pagination.has_next
        }

    @setup_required
    @account_initialization_required
    @role_required(modify=True)
    def post(self):
        """Tạo User mới"""
        parser = reqparse.RequestParser()
        parser.add_argument('email', type=email,
                            required=True, location='json')
        parser.add_argument('name', type=str_len(
            30), required=True, location='json')
        parser.add_argument('password', type=valid_password,
                            required=True, location='json')
        parser.add_argument('role', type=str, default='normal', location='json')
        parser.add_argument('plan_id', type=str, required=False, location='json')
        parser.add_argument('plan_details', type=dict, required=False, location='json')
        args = parser.parse_args()
        referer = request.headers.get('Referer')

        # Register
        account = RegisterService.register(
            email=args['email'],
            name=args['name'],
            password=args['password'],
            referer=referer
        )

        # Set role nếu có (convert string to enum)
        if args.get('role'):
            try:
                account.role = AccountRole(args['role'])
            except ValueError:
                account.role = AccountRole.normal
            db.session.commit()

        # Tạo tenant với plan_id và plan_details nếu có
        plan_id = args.get('plan_id')
        # Convert empty string to None
        if plan_id and isinstance(plan_id, str) and plan_id.strip() == '':
            plan_id = None
        
        plan_details = args.get('plan_details') if args.get('plan_details') else None
        
        TenantService.create_owner_tenant_if_not_exist(account, plan_id=plan_id, plan_details=plan_details)

        AccountService.update_last_login(account, request)

        return {
            'result': 'success',
            'user': {
                'id': str(account.id),
                'email': account.email,
                'role': account.role.value
            }
        }, 201

    @setup_required
    @account_initialization_required
    @role_required(modify=True)
    def put(self):
        """Cập nhật thông tin Workspace Owner"""
        parser = reqparse.RequestParser()
        parser.add_argument('user_id', type=str, required=True, location='json')
        parser.add_argument('system_role', type=str, required=False, location='json')
        parser.add_argument('phone_number', type=str, required=False, location='json')  # Thêm dòng này
        parser.add_argument('quota', type=dict, required=False, location='json')
        parser.add_argument('plan_id', type=str, required=False, location='json')
        args = parser.parse_args()

        plan_id = args.get('plan_id')
        if plan_id and isinstance(plan_id, str) and plan_id.strip() == '':
            plan_id = None

        result = AdminAccountService.update_workspace_owner(
            operator=current_user,
            user_id=args['user_id'],
            system_role=args.get('system_role'),
            phone_number=args.get('phone_number'),  # Thêm dòng này
            quota_updates=args.get('quota'),
            plan_id=plan_id
        )

        # Use service method to format response
        formatted_data = AdminAccountService.format_workspace_owner_item(
            result['account'],
            result['tenant'],
            result['quota'],
            result.get('usage')
        )

        return {
            'result': 'success',
            'data': formatted_data
        }

    @setup_required
    @account_initialization_required
    @role_required(modify=True)
    def delete(self):
        """Xóa User"""
        parser = reqparse.RequestParser()
        parser.add_argument('user_id', type=str, required=True, location='json')
        args = parser.parse_args()

        AdminAccountService.delete_user(operator=current_user, user_id=args['user_id'])
        return {'result': 'success', 'message': 'User deleted successfully'}



class AdminTenantMembersApi(Resource):
    """ Lấy danh sách members của 1 tennant cụ thể """
    
    @setup_required
    @account_initialization_required
    @role_required()
    @marshal_with(account_with_role_list_fields)
    def get(self, tenant_id):
        """ Lấy danh sách members của 1 tennant cụ thể """

        # Lấy tenant theo ID
        tenant = Tenant.query.filter_by(id=tenant_id).first()
        if not tenant:
            return {'code': 'tenant-not-found', 'message': 'Tenant not found'}, 404
        
        # Lấy members của tenant
        members = TenantService.get_tenant_members(tenant)
        
        return {'result': 'success', 'accounts': members}, 200


class AdminAllMembersApi(Resource):
    """Lấy danh sách tất cả members từ tất cả tenants"""
    
    @setup_required
    @account_initialization_required
    @role_required()
    def get(self):
        """Lấy danh sách tất cả members với pagination, search, sort"""
        page = request.args.get('page', default=1, type=int)
        limit = request.args.get('limit', default=20, type=int)
        keyword = request.args.get('keyword', default=None, type=str)
        sort_by = request.args.get('sort_by', default='created_at', type=str)
        sort_direction = request.args.get('sort_direction', default='desc', type=str)

        pagination = AdminAccountService.get_all_members(
            operator=current_user,
            page=page,
            per_page=limit,
            keyword=keyword,
            sort_by=sort_by,
            sort_direction=sort_direction
        )

        # Format data using service method
        data = [
            AdminAccountService.format_member_item(account, tenant_account_join, tenant)
            for account, tenant_account_join, tenant in pagination.items
        ]

        return {
            'data': data,
            'page': page,
            'limit': limit,
            'total': pagination.total,
            'has_more': pagination.has_next
        }

    @setup_required
    @account_initialization_required
    @role_required(modify=True)
    def delete(self):
        """Xóa member (xóa hoàn toàn account và tất cả dữ liệu liên quan)"""
        parser = reqparse.RequestParser()
        parser.add_argument('member_id', type=str, required=True, location='json')
        parser.add_argument('tenant_id', type=str, required=False, location='json')
        args = parser.parse_args()

        AdminAccountService.remove_member_from_tenant(
            operator=current_user,
            member_id=args['member_id'],
            tenant_id=args.get('tenant_id')  # Optional, không sử dụng nhưng giữ để tương thích
        )
        return {'result': 'success', 'message': 'Member deleted successfully'}


# ------------------------------------------------------------------
# TỰ ĐĂNG KÝ URL (Self-registering)
# ------------------------------------------------------------------
# Chỉ hoạt động nếu file này được import SAU KHI biến 'api' đã khởi tạo
api.add_resource(AdminAccountListApi, '/admin/users')
api.add_resource(AdminTenantMembersApi, '/admin/tenants/<uuid:tenant_id>/members')
api.add_resource(AdminAllMembersApi, '/admin/members')