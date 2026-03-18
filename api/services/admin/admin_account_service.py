import base64
import secrets
from datetime import datetime, timezone

from typing import Optional
from werkzeug.exceptions import Forbidden, BadRequest, NotFound

from extensions.ext_database import db
from models.account import Account, AccountStatus, AccountRole, Tenant, TenantAccountJoin, TenantQuota, TenantUsage, AccountIntegrate
from libs.password import hash_password


class AdminAccountService:

    @classmethod
    def _check_permission(cls, operator: Account, target_role: str):
        """
        Check permission based on the principle:
        SuperAdmin has all permissions. Other operators must have a HIGHER level than the target account.
        """
        # 1. SuperAdmin có mọi quyền - bypass kiểm tra
        if operator.role == AccountRole.superAdmin or operator.role.value == 'superAdmin':
            return

        operator_level = AccountRole.get_level(operator.role)
        target_level = AccountRole.get_level(target_role)

        # 2. Chặn normal ngay lập tức (không có quyền modify)
        if not AccountRole.can_modify(operator.role):
            raise Forbidden("Bạn không có quyền thực hiện thao tác này.")

        # 3. Nguyên tắc cấp trên quản lý cấp dưới (Operator > Target)
        # - admin (2) > viewer (1) -> OK
        # - admin (2) > admin (2) -> LỖI (Không được sửa đồng cấp)
        if operator_level <= target_level:
            raise Forbidden(
                f"Quyền hạn của bạn ({operator.role}) không đủ để tác động lên tài khoản cấp {target_role}."
            )

    @staticmethod
    def _hash_password_dify_style(password: str) -> tuple[str, str]:
        """Mã hóa mật khẩu theo chuẩn Dify"""
        salt = secrets.token_bytes(16)
        base64_salt = base64.b64encode(salt).decode()
        password_hashed = hash_password(password, salt)
        base64_password_hashed = base64.b64encode(password_hashed).decode()
        return base64_password_hashed, base64_salt

    # =========================================================================
    # PUBLIC METHODS (Chỉ còn Create và Delete)
    # =========================================================================

    @classmethod
    def get_users(cls, operator: Account, page: int, per_page: int, keyword: str = None):
        """
        Lấy danh sách user.
        BẮT BUỘC: Operator phải có quyền truy cập admin (viewer trở lên).
        """
        if not AccountRole.can_access_admin(operator.role):
            raise Forbidden("Bạn không có quyền truy cập danh sách người dùng.")

        query = Account.query
        
        if keyword:
            search = f"%{keyword}%"
            query = query.filter(db.or_(Account.name.ilike(search), Account.email.ilike(search)))

        pagination = query.order_by(Account.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        return pagination

    @classmethod
    def create_user(cls, operator: Account, name: str, email: str, password: str, role: str):
        """
        Tạo user mới.
        Admin chỉ tạo được normal/viewer. SuperAdmin tạo được cả admin.
        """
        # 1. Kiểm tra quyền: Operator có đủ trình để tạo ra Role này không?
        cls._check_permission(operator, role)

        # 2. Kiểm tra trùng email
        if Account.query.filter_by(email=email).first():
            raise BadRequest("Email này đã tồn tại trong hệ thống.")

        # 3. Convert role string to enum
        try:
            role_enum = AccountRole(role)
        except ValueError:
            raise BadRequest(f"Role '{role}' không hợp lệ. Các giá trị hợp lệ: superAdmin, admin, viewer, normal")

        # 4. Mã hóa pass và lưu
        pw_hash, pw_salt = cls._hash_password_dify_style(password)

        new_account = Account(
            name=name,
            email=email,
            password=pw_hash,
            password_salt=pw_salt,
            role=role_enum,
            status=AccountStatus.ACTIVE.value,
            interface_language='en-US',
            timezone='UTC',
            initialized_at=datetime.now(timezone.utc).replace(tzinfo=None)
        )

        db.session.add(new_account)
        db.session.commit()

        return new_account

    @classmethod
    def delete_user(cls, operator: Account, user_id: str):
        """
        Xóa user và các dữ liệu liên quan.
        Admin chỉ xóa được normal/viewer. SuperAdmin xóa được cả admin.
        """
        # Không bao giờ cho phép tự xóa mình (dù là superAdmin)
        if str(operator.id) == str(user_id):
            raise BadRequest("Không thể tự xóa tài khoản của chính mình.")

        target_account = Account.query.filter_by(id=user_id).first()
        if not target_account:
            raise NotFound("User không tồn tại.")

        # 1. Kiểm tra quyền: Operator có đủ trình để xóa người có Role này không?
        cls._check_permission(operator, target_account.role)

        # 2. Xóa các bảng phụ thuộc trước khi xóa account
        # 2.1. Lấy danh sách tenant mà user là owner
        owner_tenant_joins = TenantAccountJoin.query.filter_by(
            account_id=user_id,
            role='owner'
        ).all()

        for join in owner_tenant_joins:
            tenant_id = join.tenant_id
            # Xóa TenantQuota
            TenantQuota.query.filter_by(tenant_id=tenant_id).delete()
            # Xóa tất cả TenantAccountJoin của tenant này (bao gồm cả members khác)
            TenantAccountJoin.query.filter_by(tenant_id=tenant_id).delete()
            # Xóa Tenant
            Tenant.query.filter_by(id=tenant_id).delete()

        # 2.2. Xóa các TenantAccountJoin còn lại (user là member của workspace khác)
        TenantAccountJoin.query.filter_by(account_id=user_id).delete()

        # 2.3. Xóa AccountIntegrate (OAuth integrations)
        AccountIntegrate.query.filter_by(account_id=user_id).delete()

        # 3. Xóa Account
        db.session.delete(target_account)
        db.session.commit()

    # =========================================================================
    # WORKSPACE OWNER METHODS
    # =========================================================================

    @classmethod
    def get_workspace_owners(
        cls,
        operator: Account,
        page: int,
        per_page: int,
        keyword: Optional[str] = None,
        sort_by: str = 'created_at',
        sort_direction: str = 'desc'
    ):
        """
        Lấy danh sách workspace owners với thông tin quota.
        Chỉ list các account là owner của workspace.

        Args:
            sort_by: 'created_at' hoặc 'name'
            sort_direction: 'asc' hoặc 'desc'
        """
        if not AccountRole.can_access_admin(operator.role):
            raise Forbidden("Bạn không có quyền truy cập danh sách người dùng.")

        # Query join 5 bảng (thêm TenantUsage)
        query = db.session.query(Account, Tenant, TenantQuota, TenantUsage, TenantAccountJoin) \
            .join(TenantAccountJoin, Account.id == TenantAccountJoin.account_id) \
            .join(Tenant, TenantAccountJoin.tenant_id == Tenant.id) \
            .outerjoin(TenantQuota, Tenant.id == TenantQuota.tenant_id) \
            .outerjoin(TenantUsage, Tenant.id == TenantUsage.tenant_id) \
            .filter(TenantAccountJoin.role == 'owner')

        # Search by name or email
        if keyword:
            search = f"%{keyword}%"
            query = query.filter(db.or_(Account.name.ilike(search), Account.email.ilike(search)))

        # Dynamic sorting
        from sqlalchemy import func
        if sort_by == 'used_message':
            # Sort by TenantUsage.used_message (treat null as 0)
            sort_column = func.coalesce(TenantUsage.used_message, 0)
        elif sort_by == 'used_token':
            # Sort by TenantUsage.used_token (treat null as 0)
            sort_column = func.coalesce(TenantUsage.used_token, 0)
        elif sort_by == 'created_at':
            sort_column = Account.created_at
        else:
            # Default to name
            sort_column = Account.name
        
        if sort_direction == 'asc':
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())

        pagination = query.paginate(page=page, per_page=per_page, error_out=False)

        return pagination

    @classmethod
    def get_all_members(
        cls,
        operator: Account,
        page: int,
        per_page: int,
        keyword: Optional[str] = None,
        sort_by: str = 'created_at',
        sort_direction: str = 'desc'
    ):
        """
        Lấy danh sách tất cả members từ tất cả tenants (không chỉ owner).
        Mỗi account chỉ xuất hiện 1 lần, chọn tenant có role cao nhất.
        
        Args:
            operator: Account có quyền admin
            page: Số trang
            per_page: Số items mỗi trang
            keyword: Từ khóa tìm kiếm (name, email)
            sort_by: 'name', 'created_at', 'updated_at'
            sort_direction: 'asc' hoặc 'desc'
        """
        if not AccountRole.can_access_admin(operator.role):
            raise Forbidden("Bạn không có quyền truy cập danh sách members.")
        
        from models.account import TenantAccountRole
        
        # Role priority mapping
        role_priority_map = {
            TenantAccountRole.OWNER.value: 4,
            TenantAccountRole.ADMIN.value: 3,
            TenantAccountRole.EDITOR.value: 2,
            TenantAccountRole.NORMAL.value: 1,
        }
        
        # Query tất cả members từ tất cả tenants
        all_results = db.session.query(Account, TenantAccountJoin, Tenant) \
            .join(TenantAccountJoin, Account.id == TenantAccountJoin.account_id) \
            .join(Tenant, TenantAccountJoin.tenant_id == Tenant.id) \
            .all()
        
        # Search by name or email (trước khi deduplicate)
        if keyword:
            search_lower = keyword.lower().strip()
            all_results = [
                (acc, taj, t) for acc, taj, t in all_results
                if search_lower in (acc.name or '').lower() or search_lower in (acc.email or '').lower()
            ]
        
        # Deduplicate: mỗi account chỉ giữ lại tenant có role cao nhất
        account_map = {}
        for account, tenant_account_join, tenant in all_results:
            account_id = str(account.id)
            current_role = tenant_account_join.role
            current_priority = role_priority_map.get(current_role, 0)
            
            if account_id not in account_map:
                account_map[account_id] = (account, tenant_account_join, tenant, current_priority)
            else:
                # So sánh priority, giữ lại tenant có role cao hơn
                existing_priority = account_map[account_id][3]
                if current_priority > existing_priority:
                    account_map[account_id] = (account, tenant_account_join, tenant, current_priority)
                elif current_priority == existing_priority:
                    # Nếu cùng priority, chọn tenant được join sớm hơn (created_at nhỏ hơn)
                    existing_join = account_map[account_id][1]
                    if tenant_account_join.created_at < existing_join.created_at:
                        account_map[account_id] = (account, tenant_account_join, tenant, current_priority)
        
        # Convert dict values back to list of tuples
        deduplicated_results = [
            (acc, taj, t) for acc, taj, t, _ in account_map.values()
        ]
        
        # Sort results
        if sort_by == 'name':
            deduplicated_results.sort(
                key=lambda x: (x[0].name or '').lower(),
                reverse=(sort_direction == 'desc')
            )
        elif sort_by == 'updated_at':
            deduplicated_results.sort(
                key=lambda x: x[0].updated_at or x[0].created_at,
                reverse=(sort_direction == 'desc')
            )
        elif sort_by == 'created_at':
            deduplicated_results.sort(
                key=lambda x: x[0].created_at,
                reverse=(sort_direction == 'desc')
            )
        
        # Manual pagination
        total = len(deduplicated_results)
        start = (page - 1) * per_page
        end = start + per_page
        paginated_results = deduplicated_results[start:end]
        
        # Create a pagination-like object
        class SimplePagination:
            def __init__(self, items, total, page, per_page):
                self.items = items
                self.total = total
                self.page = page
                self.per_page = per_page
                self.pages = (total + per_page - 1) // per_page
                self.has_next = page < self.pages
                self.has_prev = page > 1
        
        return SimplePagination(paginated_results, total, page, per_page)

    @classmethod
    def remove_member_from_tenant(
        cls,
        operator: Account,
        member_id: str,
        tenant_id: str
    ):
        """
        Xóa member (xóa hoàn toàn account và tất cả dữ liệu liên quan).
        Tương tự như delete_user nhưng được gọi từ members list.
        
        Args:
            operator: Account có quyền admin
            member_id: ID của member cần xóa
            tenant_id: ID của tenant (không sử dụng, chỉ để tương thích với API)
        """
        # Sử dụng delete_user để xóa hoàn toàn account
        cls.delete_user(operator, member_id)

    @staticmethod
    def format_member_item(account: Account, tenant_account_join: TenantAccountJoin, tenant: Tenant) -> dict:
        """
        Format member data thành response item
        
        Args:
            account: Account object
            tenant_account_join: TenantAccountJoin object
            tenant: Tenant object
            
        Returns:
            dict: Formatted response item
        """
        created_at_timestamp = None
        if account.created_at:
            created_at_timestamp = int(account.created_at.timestamp())
        
        updated_at_timestamp = None
        if account.updated_at:
            updated_at_timestamp = int(account.updated_at.timestamp())
        elif account.created_at:
            # Fallback to created_at if updated_at is not set
            updated_at_timestamp = int(account.created_at.timestamp())
        
        return {
            'id': str(account.id),
            'name': account.name,
            'email': account.email,
            'role': tenant_account_join.role,  # workspace_role
            'created_at': created_at_timestamp,
            'updated_at': updated_at_timestamp,
            'tenant_id': str(tenant.id),
            'tenant_name': tenant.name,
        }

    @classmethod
    def update_workspace_owner(
        cls,
        operator: Account,
        user_id: str,
        system_role: Optional[str] = None,
        phone_number: Optional[str] = None,  # Thêm parameter này
        quota_updates: Optional[dict] = None,
        plan_id: Optional[str] = None
    ):
        """
        Cập nhật thông tin workspace owner.
        - system_role: role hệ thống (superAdmin, admin, viewer, normal)
        - phone_number: số điện thoại
        - quota_updates: dict chứa các fields cần update trong TenantQuota
        - plan_id: ID của plan mới để gán cho tenant
        """
        if not AccountRole.can_modify(operator.role):
            raise Forbidden("Bạn không có quyền chỉnh sửa thông tin người dùng.")

        # 1. Tìm target account
        target_account = Account.query.filter_by(id=user_id).first()
        if not target_account:
            raise NotFound("User không tồn tại.")

        # 2. Tìm workspace mà user này là owner
        tenant_join = TenantAccountJoin.query.filter_by(
            account_id=user_id,
            role='owner'
        ).first()
        if not tenant_join:
            raise NotFound("User này không phải là owner của workspace nào.")

        # 3. Tìm tenant và quota
        tenant = Tenant.query.filter_by(id=tenant_join.tenant_id).first()
        tenant_quota = TenantQuota.query.filter_by(tenant_id=tenant_join.tenant_id).first()

        # 4. Update plan_id nếu có
        if plan_id is not None:
            from models.account import TenantPlan
            # Validate plan_id exists
            plan = TenantPlan.query.filter_by(id=plan_id).first()
            if not plan:
                raise BadRequest(f"Plan với ID {plan_id} không tồn tại.")
            tenant.plan_id = plan_id

        # 5. Update system_role nếu có
        if system_role is not None:
            # Check permission: operator phải có level cao hơn cả target hiện tại VÀ role mới
            cls._check_permission(operator, target_account.role)
            cls._check_permission(operator, system_role)
            # Convert string to enum
            try:
                target_account.role = AccountRole(system_role)
            except ValueError:
                raise BadRequest(f"Role '{system_role}' không hợp lệ. Các giá trị hợp lệ: superAdmin, admin, viewer, normal")

        # Thêm phần này: Update phone_number nếu có
        if phone_number is not None:
            target_account.phone_number = phone_number

        # 6. Update quota nếu có
        if quota_updates and tenant_quota:
            import logging
            logging.info(f"Updating quota for tenant {tenant.id} with updates: {quota_updates}")
            
            # Update remaining fields
            if 'remaining_messages' in quota_updates:
                tenant_quota.remaining_messages = quota_updates['remaining_messages']
            if 'remaining_tokens' in quota_updates:
                tenant_quota.remaining_tokens = quota_updates['remaining_tokens']

            # Update expiry_date
            if 'expiry_date' in quota_updates:
                expiry = quota_updates['expiry_date']
                if isinstance(expiry, str):
                    # Parse ISO format string
                    expiry = datetime.fromisoformat(expiry.replace('Z', '+00:00'))
                    expiry = expiry.replace(tzinfo=None)  # Store as naive UTC
                tenant_quota.expiry_date = expiry

            # Update plan_details (max_* fields)
            # Nếu có cập nhật plan_id, lấy plan_details từ plan mới, sau đó merge với quota_updates
            if plan_id is not None:
                from models.account import TenantPlan
                plan = TenantPlan.query.filter_by(id=plan_id).first()
                if plan and plan.details:
                    plan_details = plan.details.copy()
                    logging.info(f"Loaded plan_details from plan {plan_id}: {plan_details}")
                else:
                    plan_details = tenant_quota.plan_details.copy() if tenant_quota.plan_details else {}
                    logging.info(f"Plan not found or no details, using existing: {plan_details}")
            else:
                plan_details = tenant_quota.plan_details.copy() if tenant_quota.plan_details else {}
                logging.info(f"No plan_id update, using existing plan_details: {plan_details}")
            
            # Merge với quota_updates để override các giá trị cụ thể
            if 'max_messages_per_month' in quota_updates:
                plan_details['max_messages_per_month'] = quota_updates['max_messages_per_month']
                logging.info(f"Updated max_messages_per_month to {quota_updates['max_messages_per_month']}")
            if 'max_tokens_per_month' in quota_updates:
                plan_details['max_tokens_per_month'] = quota_updates['max_tokens_per_month']
                logging.info(f"Updated max_tokens_per_month to {quota_updates['max_tokens_per_month']}")
            if 'max_members' in quota_updates:
                plan_details['max_members'] = quota_updates['max_members']
                logging.info(f"Updated max_members to {quota_updates['max_members']}")
            if 'max_apps' in quota_updates:
                plan_details['max_apps'] = quota_updates['max_apps']
                logging.info(f"Updated max_apps to {quota_updates['max_apps']}")
            if 'max_datasets' in quota_updates:
                plan_details['max_datasets'] = quota_updates['max_datasets']
                logging.info(f"Updated max_datasets to {quota_updates['max_datasets']}")
            if 'max_documents' in quota_updates:
                plan_details['max_documents'] = quota_updates['max_documents']
                logging.info(f"Updated max_documents to {quota_updates['max_documents']}")
            
            logging.info(f"Final plan_details before save: {plan_details}")
            tenant_quota.plan_details = plan_details
            tenant_quota.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)

        target_account.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.session.commit()

        # Get usage
        tenant_usage = TenantUsage.query.filter_by(tenant_id=tenant.id).first()

        return {
            'account': target_account,
            'tenant': tenant,
            'quota': tenant_quota,
            'usage': tenant_usage
        }

    @staticmethod
    def format_workspace_owner_item(account: Account, tenant: Tenant, quota: Optional[TenantQuota], usage: Optional[TenantUsage] = None) -> dict:
        """
        Format workspace owner data thành response item
        
        Args:
            account: Account object
            tenant: Tenant object
            quota: TenantQuota object (optional)
            usage: TenantUsage object (optional)
            
        Returns:
            dict: Formatted response item
        """
        from models.account import TenantPlan
        
        # Get plan name
        plan_name = None
        if tenant.plan_id:
            plan = TenantPlan.query.filter_by(id=tenant.plan_id).first()
            if plan:
                plan_name = plan.name
        
        item = {
            'id': str(account.id),
            'name': account.name,
            'email': account.email,
            'phone_number': account.phone_number,
            'system_role': account.role.value,
            'status': account.status,
            'created_at': int(account.created_at.timestamp()),
            'last_login_at': int(account.last_login_at.timestamp()) if account.last_login_at else None,
            'workspace': {
                'id': str(tenant.id),
                'name': tenant.name,
                'plan_id': str(tenant.plan_id) if tenant.plan_id else None,
                'plan_name': plan_name,
                'quota': None
            }
        }

        if quota:
            plan_details = quota.plan_details or {}
            item['workspace']['quota'] = {
                'remaining_messages': quota.remaining_messages,
                'remaining_tokens': quota.remaining_tokens,
                'max_messages_per_month': plan_details.get('max_messages_per_month', 0),
                'max_tokens_per_month': plan_details.get('max_tokens_per_month', 0),
                'max_members': plan_details.get('max_members', 0),
                'max_apps': plan_details.get('max_apps', 0),
                'max_datasets': plan_details.get('max_datasets', 0),
                'max_documents': plan_details.get('max_documents', 0),
                'expiry_date': int(quota.expiry_date.timestamp()) if quota.expiry_date else None,
                'is_expired': quota.is_expired
            }
        
        # Add usage data
        if usage:
            item['workspace']['usage'] = {
                'used_message': usage.used_message,
                'used_token': usage.used_token
            }
        else:
            item['workspace']['usage'] = {
                'used_message': 0,
                'used_token': 0
            }

        return item