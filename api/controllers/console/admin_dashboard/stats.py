from flask import request
from flask_restful import Resource

from controllers.console import api
from controllers.console.setup import setup_required
from controllers.console.wraps import account_initialization_required, role_required
from services.admin.stats_service import AdminStatsService


# --- API 1: Lấy tổng số user ---
class AdminStatsTotalUsersApi(Resource):
    @setup_required
    @account_initialization_required
    @role_required()
    def get(self):
        data = AdminStatsService.get_total_users()

        return {
            'result': 'success',
            'data': data
        }


# --- API 2: Lấy user theo tháng ---
class AdminStatsMonthlyUsersApi(Resource):
    @setup_required
    @account_initialization_required
    @role_required()
    def get(self):
        try:
            # Nếu ko truyền thì nó tự là None -> Rất hợp lý cho logic Service mới
            month_arg = request.args.get('month', type=int)
            year_arg = request.args.get('year', type=int)
        except ValueError:
            month_arg = None
            year_arg = None

        data = AdminStatsService.get_new_users_by_time(month=month_arg, year=year_arg)

        return {
            'result': 'success',
            'data': data
        }


# --- API 3: Lấy số user expired ---
class AdminStatsExpiredUsersApi(Resource):
    @setup_required
    @account_initialization_required
    @role_required()
    def get(self):
        data = AdminStatsService.get_expired_users()

        return {
            'result': 'success',
            'data': data
        }


# =======================================================
# ĐĂNG KÝ URL
# =======================================================

# 1. URL lấy tổng: /console/api/admin/stats/users/total
api.add_resource(AdminStatsTotalUsersApi, '/admin/stats/users/total')

# 2. URL lấy theo thời gian: /console/api/admin/stats/users/period
api.add_resource(AdminStatsMonthlyUsersApi, '/admin/stats/users/period')

# 3. URL lấy số user expired: /console/api/admin/stats/users/expired
api.add_resource(AdminStatsExpiredUsersApi, '/admin/stats/users/expired')
