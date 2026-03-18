from calendar import monthrange
from datetime import datetime, timedelta
from typing import Optional
from extensions.ext_database import db
from models.account import Account, TenantAccountJoin, TenantQuota

class AdminStatsService:
    @staticmethod
    def get_total_users():
        """Count total workspace owners."""
        count = db.session.query(Account) \
            .join(TenantAccountJoin, Account.id == TenantAccountJoin.account_id) \
            .filter(TenantAccountJoin.role == 'owner') \
            .count()
        return {'count': count}

    @staticmethod
    def _count_owners_in_period(start_date: datetime, end_date: datetime) -> int:
        """Helper: Count workspace owners created within a specific period."""
        return db.session.query(Account) \
            .join(TenantAccountJoin, Account.id == TenantAccountJoin.account_id) \
            .filter(TenantAccountJoin.role == 'owner') \
            .filter(Account.created_at >= start_date) \
            .filter(Account.created_at < end_date) \
            .count()

    @staticmethod
    def get_new_users_by_time(month: Optional[int] = None, year: Optional[int] = None):
        """
        Statistics of newly created users.
        - If month + year: Get data for that month.
        - If only year: Return statistics for each month in that year.
        - If nothing: Get data for the current month.
        """
        now = datetime.now()
        target_year = year if year else now.year

        try:
            if month:
                # TRƯỜNG HỢP 1: Lấy theo THÁNG - trả về từng ngày
                _, days_in_month = monthrange(target_year, month)
                daily_data = []
                total = 0

                for day in range(1, days_in_month + 1):
                    start_date = datetime(target_year, month, day)
                    end_date = start_date + timedelta(days=1)

                    count = AdminStatsService._count_owners_in_period(start_date, end_date)
                    total += count

                    daily_data.append({
                        'day': day,
                        'count': count
                    })

                return {
                    'year': target_year,
                    'month': month,
                    'total': total,
                    'data': daily_data,
                    'scope': 'month'
                }

            elif year:
                # TRƯỜNG HỢP 2: Lấy theo NĂM - trả về từng tháng
                monthly_data = []
                total = 0

                for m in range(1, 13):
                    start_date = datetime(target_year, m, 1)
                    if m == 12:
                        end_date = datetime(target_year + 1, 1, 1)
                    else:
                        end_date = datetime(target_year, m + 1, 1)

                    count = AdminStatsService._count_owners_in_period(start_date, end_date)
                    total += count

                    monthly_data.append({
                        'month': m,
                        'count': count
                    })

                return {
                    'year': target_year,
                    'total': total,
                    'data': monthly_data,
                    'scope': 'year'
                }

            else:
                # TRƯỜNG HỢP 3: Mặc định (Tháng hiện tại)
                target_month = now.month
                start_date = datetime(target_year, target_month, 1)
                if target_month == 12:
                    end_date = datetime(target_year + 1, 1, 1)
                else:
                    end_date = datetime(target_year, target_month + 1, 1)

                count = AdminStatsService._count_owners_in_period(start_date, end_date)

                return {
                    'year': target_year,
                    'month': target_month,
                    'count': count,
                    'scope': 'month'
                }

        except ValueError:
            return {'error': 'Invalid time parameters'}

    @staticmethod
    def get_expired_users():
        """
        Statistics of expired workspace owners.
        Based on expiry_date of TenantQuota (not end_date of Account).
        Returns:
        - total_expired: Total number already expired (expiry_date < now)
        - expiring_this_month: Number that will expire this month (now <= expiry_date < end_of_month)
        - expiring_users: List of accounts that will expire this month
        """
        now = datetime.now()

        # Tính cuối tháng hiện tại
        if now.month == 12:
            end_of_month = datetime(now.year + 1, 1, 1)
        else:
            end_of_month = datetime(now.year, now.month + 1, 1)

        # Lấy danh sách tài khoản ĐÃ hết hạn (expiry_date < now)
        expired_users_query = db.session.query(Account, TenantQuota.expiry_date) \
            .join(TenantAccountJoin, Account.id == TenantAccountJoin.account_id) \
            .join(TenantQuota, TenantAccountJoin.tenant_id == TenantQuota.tenant_id) \
            .filter(TenantAccountJoin.role == 'owner') \
            .filter(TenantQuota.expiry_date < now) \
            .order_by(TenantQuota.expiry_date.desc()) \
            .all()

        expired_users = [{
            'id': str(account.id),
            'name': account.name,
            'email': account.email,
            'expiry_date': int(expiry_date.timestamp())
        } for account, expiry_date in expired_users_query]

        total_expired = len(expired_users)

        # Lấy danh sách tài khoản SẼ hết hạn trong tháng này (now <= expiry_date < end_of_month)
        expiring_users_query = db.session.query(Account, TenantQuota.expiry_date) \
            .join(TenantAccountJoin, Account.id == TenantAccountJoin.account_id) \
            .join(TenantQuota, TenantAccountJoin.tenant_id == TenantQuota.tenant_id) \
            .filter(TenantAccountJoin.role == 'owner') \
            .filter(TenantQuota.expiry_date >= now) \
            .filter(TenantQuota.expiry_date < end_of_month) \
            .order_by(TenantQuota.expiry_date.asc()) \
            .all()

        expiring_users = [{
            'id': str(account.id),
            'name': account.name,
            'email': account.email,
            'expiry_date': int(expiry_date.timestamp())
        } for account, expiry_date in expiring_users_query]

        return {
            'total_expired': total_expired,
            'expired_users': expired_users,
            'expiring_this_month': len(expiring_users),
            'expiring_users': expiring_users,
            'current_month': now.month,
            'current_year': now.year
        }