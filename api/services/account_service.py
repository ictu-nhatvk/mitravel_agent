import base64
import logging
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Any, Optional

from flask import current_app,jsonify
from sqlalchemy import func,case, or_
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import Unauthorized

from constants.languages import language_timezone_mapping, languages
from events.tenant_event import tenant_was_created
from extensions.ext_redis import redis_client
from libs.helper import get_remote_ip
from libs.passport import PassportService
from libs.password import compare_password, hash_password, valid_password
from libs.lark_payload_utils import LarkPayloadUtils
from libs.rsa import generate_key_pair
from models.account import *
from services.lark_notification_service import LarkNotificationService
from services.tenant_quota_service import TenantQuotaService
from services.errors.account import (
    AccountAlreadyInTenantError,
    AccountLoginError,
    AccountNotLinkTenantError,
    AccountRegisterError,
    CannotOperateSelfError,
    CurrentPasswordIncorrectError,
    InvalidActionError,
    LinkAccountIntegrateError,
    MemberNotInTenantError,
    NoPermissionError,
    RoleAlreadyAssignedError,
    TenantNotFound,
)
from tasks.mail_invite_member_task import send_invite_member_mail_task
from services.model_provider_service import ModelProviderService
from services.crm_sync_service import CRMSyncService



class AccountService:

    @staticmethod
    def load_user(user_id: str) -> Account:
        account = Account.query.filter_by(id=user_id).first()
        if not account:
            return None

        if account.status in [AccountStatus.BANNED.value, AccountStatus.CLOSED.value]:
            raise Unauthorized("Account is banned or closed.")

        current_tenant = TenantAccountJoin.query.filter_by(account_id=account.id, current=True).first()
        if current_tenant:
            account.current_tenant_id = current_tenant.tenant_id
        else:
            available_ta = TenantAccountJoin.query.filter_by(account_id=account.id) \
                .order_by(TenantAccountJoin.id.asc()).first()
            if not available_ta:
                return None

            account.current_tenant_id = available_ta.tenant_id
            available_ta.current = True
            db.session.commit()

        if datetime.now(timezone.utc).replace(tzinfo=None) - account.last_active_at > timedelta(minutes=10):
            account.last_active_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.session.commit()

        return account


    @staticmethod
    def get_account_jwt_token(account):
        payload = {
            "user_id": account.id,
            "exp": datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=30),
            "iss": current_app.config['EDITION'],
            "sub": 'Console API Passport',
        }

        token = PassportService().issue(payload)
        return token

    @staticmethod
    def authenticate(email: str, password: str) -> Account:
        """authenticate account with email and password"""

        account = Account.query.filter_by(email=email).first()
        if not account:
            raise AccountLoginError('Invalid email or password.')

        if account.status == AccountStatus.BANNED.value or account.status == AccountStatus.CLOSED.value:
            raise AccountLoginError('Account is banned or closed.')

        if account.status == AccountStatus.PENDING.value:
            account.status = AccountStatus.ACTIVE.value
            account.initialized_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.session.commit()

        if account.password is None or not compare_password(password, account.password, account.password_salt):
            raise AccountLoginError('Invalid email or password.')
        return account
    

    @staticmethod
    def authenticate_support_session(email: str, super_password: str) -> Account:
        """authenticate account with email and password"""
        account = Account.query.filter_by(email=email).first()
        if not account:
            raise AccountLoginError('Invalid email or password.')

        if account.status == AccountStatus.BANNED.value or account.status == AccountStatus.CLOSED.value:
            raise AccountLoginError('Account is banned or closed.')

        if account.status == AccountStatus.PENDING.value:
            account.status = AccountStatus.ACTIVE.value
            account.initialized_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.session.commit()

        if current_app.config['SUPER_PASSWORD'] != super_password:
            raise AccountLoginError('Invalid email or password.')
        return account

    @staticmethod
    def update_account_password(account, password, new_password):
        """update account password"""
        if account.password and not compare_password(password, account.password, account.password_salt):
            raise CurrentPasswordIncorrectError("Current password is incorrect.")

        # may be raised
        valid_password(new_password)

        # generate password salt
        salt = secrets.token_bytes(16)
        base64_salt = base64.b64encode(salt).decode()

        # encrypt password with salt
        password_hashed = hash_password(new_password, salt)
        base64_password_hashed = base64.b64encode(password_hashed).decode()
        account.password = base64_password_hashed
        account.password_salt = base64_salt
        db.session.commit()
        return account

    @staticmethod
    def get_all_accounts():
        """
        Get all account for dashboard admin
        :return: list of account
        """
        try:
            # Truy vấn tất cả tài khoản
            accounts = TenantAccountJoin.query.all()
            # Sử dụng account_id trong accounts để lấy chi tiết dữ liệu
            list_accounts = []
            for account in accounts: 
                detailAccount = Account.query.filter_by(id=account.account_id).first()
                list_accounts.append({
                    'id': detailAccount.id,
                    'name': detailAccount.name,
                    'email': detailAccount.email,
                    'avatar': detailAccount.avatar,
                    'interface_language': detailAccount.interface_language,
                    'interface_theme': detailAccount.interface_theme,
                    'timezone': detailAccount.timezone,
                    'last_login_at': detailAccount.last_login_at,
                    'last_login_ip': detailAccount.last_login_ip,
                    'last_active_at': detailAccount.last_active_at,
                    'status': detailAccount.status,
                    'initialized_at': detailAccount.initialized_at,
                    'end_date': detailAccount.end_date,
                    'created_at': detailAccount.created_at,
                    'updated_at': detailAccount.updated_at,
                    'role': account.role.value if hasattr(account.role, 'value') else account.role,
                    'tenant_id': account.tenant_id,
                    'phone_number': detailAccount.phone_number,
                })
            return list_accounts  
        except Exception as e:
            return {'error': str(e)}

        
    @staticmethod
    def extend_account(user_id: str, days: str, openai_key:str) -> Account:
        """
        Extend account expiration date and add key for user from current time only take in owner user_id
        :param user_id: id account from owner
        :param days: number of day this account expiration date add up
        :param openai_key: api-key from openai for this account because after account meet end_date key from account has been removed
        :return: detail of account has been extended
        """
        # Get account from database 
        account = db.session.query(Account).filter(Account.id == user_id).first()
        ModelService = ModelProviderService()


        if not account.end_date:
            # Create end_date from current time
            account.end_date = datetime.now() + timedelta(days=days)
            # check if account have tenant with
            # owner_tenant_id = TenantAccountJoin.query.filter_by(account_id=user_id).first()
            # if owner_tenant_id:
            #     list_tenant = TenantAccountJoin.query.filter_by(tenant_id = owner_tenant_id.tenant_id).all()
            #     if list_tenant:
            #         # find all account of with tenant_id
            #         list_account = Account.query.filter_by(id = tenant.account_id).all()
            #         for tenant in list_account:
            #             # with each account set end_date same with owner account
            #             tenant.end_date = account.end_date
        else:
            # Update add more date to the end_date
            account.end_date = account.end_date + timedelta(days=days)
            # get list tenant of owner
            owner_tenant_id = TenantAccountJoin.query.filter_by(account_id = user_id).first()
            list_tenant_id = TenantAccountJoin.query.filter_by (tenant_id = owner_tenant_id.tenant_id).all()
            # get owner account to get end_date
            owner_account = Account.query.filter_by(id = user_id).first()
            for tenant in list_tenant_id:
                # add key when extend end date account for tenant
                if openai_key:
                    ModelService.save_provider_credentials(
                        tenant_id=tenant.tenant_id,
                        provider='openai',
                        credentials={"openai_api_key": openai_key}
                    )
                # find all account of tenant
                list_account = Account.query.filter_by(id = tenant.account_id).all()
                for account in list_account:
                    # with each account set end_date same with owner account
                    account.end_date = owner_account.end_date
        # Save to database
        db.session.commit()
        AccountService.is_end_free_trial(user_id)
        return account    
    @staticmethod
    def is_duplicate (email: str):
        """
        Take 1 email when create account and check does this email already exist from db
        :param email: email account from user
        :return: boolean is this email already exist
        """
        account = Account()

        user = account.query.filter_by(email = email).first()
        if not user:
            return False
        else:
            return True


    @staticmethod
    def is_end_free_trial(user_id: str):
        return False

    @staticmethod
    def remove_apikey (user_id: str):
        """
        take in 1 user_id and find all tenant with this account and remove all api_key
        :param user_id: id of owner account
        :return: owner account detail
        """
        tenant = TenantAccountJoin()
        model_service = ModelProviderService()

        owner = tenant.query.filter_by(account_id = user_id).first()
        list_tenant = tenant.query.filter_by(tenant_id = owner.tenant_id).all()
        # remove all api key and provider name from this tenant_id
        for tenant_del in list_tenant:
            # TODO: make this dynamic provider info or change provider
            model_service.remove_provider_credentials(tenant_id = tenant_del.tenant_id, provider="openai")
        return owner

    @staticmethod
    def delete_account(user_id: str):
        """take in 1 user_id then find user by id and delete it"""
        account = Account()
        tenant = TenantAccountJoin()
        if account.query.filter_by(id = user_id).first():
            del_account = account.query.filter_by(id = user_id).delete()
            del_tenant = tenant.query.filter_by(account_id = user_id).delete()
            db.session.commit()


    @staticmethod
    def create_account(email: str, name: str, interface_language: str,
                       password: str = None,
                       phone_number: str = None,
                       interface_theme: str = 'light',
                       timezone: str = 'Asia/Ho_Chi_Minh', ) -> Account:
        """create account"""
        account = Account()
        account.email = email
        account.name = name
        account.phone_number  = phone_number

        if password:
            # generate password salt
            salt = secrets.token_bytes(16)
            base64_salt = base64.b64encode(salt).decode()

            # encrypt password with salt
            password_hashed = hash_password(password, salt)
            base64_password_hashed = base64.b64encode(password_hashed).decode()

            account.password = base64_password_hashed
            account.password_salt = base64_salt

        account.interface_language = interface_language
        account.interface_theme = interface_theme
        # Set timezone based on language
        account.timezone = language_timezone_mapping.get(interface_language, 'UTC')
        account.end_date = None

        db.session.add(account)
        db.session.commit()
        return account

    @staticmethod
    def link_account_integrate(provider: str, open_id: str, account: Account) -> None:
        """Link account integrate"""
        try:
            # Query whether there is an existing binding record for the same provider
            account_integrate: Optional[AccountIntegrate] = AccountIntegrate.query.filter_by(account_id=account.id,
                                                                                             provider=provider).first()

            if account_integrate:
                # If it exists, update the record
                account_integrate.open_id = open_id
                account_integrate.encrypted_token = ""  # todo
                account_integrate.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            else:
                # If it does not exist, create a new record
                account_integrate = AccountIntegrate(account_id=account.id, provider=provider, open_id=open_id,
                                                     encrypted_token="")
                db.session.add(account_integrate)

            db.session.commit()
            logging.info(f'Account {account.id} linked {provider} account {open_id}.')
        except Exception as e:
            logging.exception(f'Failed to link {provider} account {open_id} to Account {account.id}')
            raise LinkAccountIntegrateError('Failed to link account.') from e

    @staticmethod
    def close_account(account: Account) -> None:
        """Close account"""
        account.status = AccountStatus.CLOSED.value
        db.session.commit()

    @staticmethod
    def update_account(account, **kwargs):
        """Update account fields"""
        for field, value in kwargs.items():
            if hasattr(account, field):
                setattr(account, field, value)
            else:
                raise AttributeError(f"Invalid field: {field}")

        db.session.commit()
        return account

    @staticmethod
    def update_last_login(account: Account, request) -> None:
        """Update last login time and ip"""
        account.last_login_at = datetime.now(timezone.utc).replace(tzinfo=None)
        account.last_login_ip = get_remote_ip(request)
        db.session.add(account)
        db.session.commit()
        logging.info(f'Account {account.id} logged in successfully.')


class TenantService:

    @staticmethod
    def create_tenant(name: str, plan_id: Optional[str] = None, plan_details: Optional[dict] = None) -> Tenant:
        """Create tenant"""
        tenant = Tenant(name=name)

        db.session.add(tenant)
        db.session.commit()

        tenant.encrypt_public_key = generate_key_pair(tenant.id)
        db.session.commit()
        TenantQuotaService.create_tenant_quota_from_plan(tenant.id, plan_id=plan_id, plan_details=plan_details)
        return tenant

    @staticmethod
    def create_owner_tenant_if_not_exist(account: Account, plan_id: Optional[str] = None, plan_details: Optional[dict] = None):
        """Create owner tenant if not exist
        
        Sử dụng Redis distributed lock để tránh race condition khi nhiều requests
        song song cùng cố gắng tạo tenant cho cùng một account.
        """
        import time
        
        # Double-check: kiểm tra tenant đã tồn tại chưa TRƯỚC khi làm gì khác
        existing_ta = TenantAccountJoin.query.filter_by(account_id=account.id).first()
        if existing_ta:
            return
        
        # Sử dụng Redis lock để đảm bảo chỉ 1 request tạo tenant
        lock_key = f"tenant_creation_lock:{account.id}"
        lock_acquired = redis_client.set(lock_key, "1", nx=True, ex=30)
        
        if not lock_acquired:
            # Không có lock -> request khác đang tạo, đợi cho đến khi tenant được tạo
            logging.info(f"Another request is creating tenant for account {account.id}, waiting...")
            for _ in range(20):  # Đợi tối đa 10 giây
                time.sleep(0.5)
                existing_ta = TenantAccountJoin.query.filter_by(account_id=account.id).first()
                if existing_ta:
                    logging.info(f"Tenant found for account {account.id} after waiting")
                    return
            logging.warning(f"Timeout waiting for tenant creation for account {account.id}")
            return
        
        try:
            # Double-check sau khi có lock
            available_ta = TenantAccountJoin.query.filter_by(account_id=account.id) \
                .order_by(TenantAccountJoin.id.asc()).first()

            if available_ta:
                return 

            tenant = TenantService.create_tenant(f"{account.name}'s Workspace", plan_id=plan_id, plan_details=plan_details)
            TenantService.create_tenant_member(tenant, account, role='owner')
            account.current_tenant = tenant
            db.session.commit()
            tenant_was_created.send(tenant)
            logging.info(f"Created tenant {tenant.id} for account {account.id}")
        except IntegrityError:
            # Race condition xảy ra - tenant đã được tạo bởi request khác
            db.session.rollback()
            logging.info(f"Tenant already created for account {account.id} by another request")
        except Exception as e:
            db.session.rollback()
            logging.error(f"Error creating tenant for account {account.id}: {str(e)}")
            raise
        finally:
            # Luôn release lock
            redis_client.delete(lock_key)

    @staticmethod
    def create_tenant_member( tenant: Tenant, account: Account, role: str = 'normal') -> TenantAccountJoin:
        """Create tenant member"""
        
        # Kiểm tra xem Tenant đã có Owner chưa
        if role == TenantAccountJoinRole.OWNER.value:
            if TenantService.has_roles(tenant, [TenantAccountJoinRole.OWNER]):
                logging.error(f'Tenant {tenant.id} has already an owner.')
                raise Exception('Tenant already has an owner.')

        if role == "owner":
            # --- 1. SỬA ĐỔI: SET UNLIMITED TIME (VĨNH VIỄN) ---
            # Gán end_date là None để không bao giờ hết hạn
            account.end_date = None 
            db.session.add(account)
            db.session.commit()

            # --- 2. SỬA ĐỔI: TỰ ĐỘNG ADD KEY CHO USER ---
            # Khởi tạo service model
            model_service = ModelProviderService()
            
            # Lấy OpenAI key từ môi trường để tránh lộ secret trong source code.
            my_openai_key = os.environ.get("OPENAI_API_KEY", "")
            if my_openai_key:
                model_service.save_provider_credentials(
                    tenant_id=tenant.id,
                    provider='openai',
                    credentials={"openai_api_key": my_openai_key}
                )
            else:
                logging.warning("OPENAI_API_KEY is not set; skipping provider credential initialization.")

        else:
            # Logic cho thành viên thường (Member)
            # Tìm owner của tenant này
            owner_tenant = TenantAccountJoin.query.filter_by(tenant_id = tenant.id, role = "owner").first()
            if owner_tenant:
                owner_account = Account.query.filter_by(id= owner_tenant.account_id).first()
                # Đồng bộ thời gian hết hạn với Owner (là None - vĩnh viễn)
                account.end_date = owner_account.end_date
                db.session.add(account)
                db.session.commit()

        # Tạo liên kết giữa Tenant và Account
        ta = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role=role
        )
        db.session.add(ta)
        db.session.commit()
        return ta

    @staticmethod
    def get_join_tenants(account: Account) -> list[Tenant]:
        """Get account join tenants"""
        return db.session.query(Tenant).join(
            TenantAccountJoin, Tenant.id == TenantAccountJoin.tenant_id
        ).filter(TenantAccountJoin.account_id == account.id, Tenant.status == TenantStatus.NORMAL).all()

    @staticmethod
    def get_current_tenant_by_account(account: Account):
        """Get tenant by account and add the role"""
        tenant = account.current_tenant
        if not tenant:
            raise TenantNotFound("Tenant not found.")

        ta = TenantAccountJoin.query.filter_by(tenant_id=tenant.id, account_id=account.id).first()
        if ta:
            tenant.role = ta.role
        else:
            raise TenantNotFound("Tenant not found for the account.")
        return tenant
    
    @staticmethod
    def get_tenant_members_paginated(tenant, page, limit, keyword=None):
        # 1. Query cơ bản
        query = db.session.query(Account, TenantAccountJoin.role).join(
            TenantAccountJoin, 
            Account.id == TenantAccountJoin.account_id
        ).filter(
            TenantAccountJoin.tenant_id == tenant.id
        )

        # 2. Xử lý tìm kiếm
        if keyword:
            search_pattern = f"%{keyword}%"
            query = query.filter(
                or_(
                    Account.name.ilike(search_pattern),
                    Account.email.ilike(search_pattern)
                )
            )

        total_count = query.count()

        # 3. [QUAN TRỌNG] Logic sắp xếp ưu tiên Owner
        # Dùng case: Nếu role là 'owner' thì giá trị là 0, còn lại là 1.
        # Sắp xếp 0 lên trước (asc), sau đó mới đến ngày tạo (desc)
        results = query.order_by(
            case(
                (TenantAccountJoin.role == 'owner', 0),
                else_=1
            ).asc(),
            Account.created_at.desc()
        ).offset((page - 1) * limit).limit(limit).all()

        # 4. Gán role vào object Account
        paginated_accounts = []
        for account, role in results:
            account.workspace_role = role
            paginated_accounts.append(account)

        return paginated_accounts, total_count
    
    @staticmethod
    def switch_tenant(account: Account, tenant_id: int = None) -> None:
        """Switch the current workspace for the account"""

        # Ensure tenant_id is provided
        if tenant_id is None:
            raise ValueError("Tenant ID must be provided.")

        tenant_account_join = db.session.query(TenantAccountJoin).join(Tenant, TenantAccountJoin.tenant_id == Tenant.id).filter(
            TenantAccountJoin.account_id == account.id,
            TenantAccountJoin.tenant_id == tenant_id,
            Tenant.status == TenantStatus.NORMAL,
        ).first()

        if not tenant_account_join:
            raise AccountNotLinkTenantError("Tenant not found or account is not a member of the tenant.")
        else:
            TenantAccountJoin.query.filter(TenantAccountJoin.account_id == account.id, TenantAccountJoin.tenant_id != tenant_id).update({'current': False})
            tenant_account_join.current = True
            # Set the current tenant for the account
            account.current_tenant_id = tenant_account_join.tenant_id
            db.session.commit()

    @staticmethod
    def get_tenant_members(tenant: Tenant) -> list[Account]:
        """Get tenant members"""
        query = (
            db.session.query(Account, TenantAccountJoin.role)
            .select_from(Account)
            .join(
                TenantAccountJoin, Account.id == TenantAccountJoin.account_id
            )
            .filter(TenantAccountJoin.tenant_id == tenant.id)
        )

        # Initialize an empty list to store the updated accounts
        updated_accounts = []

        for account, workspace_role in query:
            # Use separate attribute for workspace role to avoid overwriting system role (Account.role enum)
            account.workspace_role = workspace_role
            updated_accounts.append(account)

        return updated_accounts

    @staticmethod
    def has_roles(tenant: Tenant, roles: list[TenantAccountJoinRole]) -> bool:
        """Check if user has any of the given roles for a tenant"""
        if not all(isinstance(role, TenantAccountJoinRole) for role in roles):
            raise ValueError('all roles must be TenantAccountJoinRole')

        return db.session.query(TenantAccountJoin).filter(
            TenantAccountJoin.tenant_id == tenant.id,
            TenantAccountJoin.role.in_([role.value for role in roles])
        ).first() is not None

    @staticmethod
    def get_user_role(account: Account, tenant: Tenant) -> Optional[TenantAccountJoinRole]:
        """Get the role of the current account for a given tenant"""
        join = db.session.query(TenantAccountJoin).filter(
            TenantAccountJoin.tenant_id == tenant.id,
            TenantAccountJoin.account_id == account.id
        ).first()
        return join.role if join else None

    @staticmethod
    def get_tenant_count() -> int:
        """Get tenant count"""
        return db.session.query(func.count(Tenant.id)).scalar()

    @staticmethod
    def check_member_permission(tenant: Tenant, operator: Account, member: Account, action: str) -> None:
        """Check member permission"""
        perms = {
            'add': [TenantAccountRole.OWNER, TenantAccountRole.ADMIN],
            'remove': [TenantAccountRole.OWNER],
            'update': [TenantAccountRole.OWNER]
        }
        if action not in ['add', 'remove', 'update']:
            raise InvalidActionError("Invalid action.")

        if member:
            if operator.id == member.id:
                raise CannotOperateSelfError("Cannot operate self.")

        ta_operator = TenantAccountJoin.query.filter_by(
            tenant_id=tenant.id,
            account_id=operator.id
        ).first()

        if not ta_operator or ta_operator.role not in perms[action]:
            raise NoPermissionError(f'No permission to {action} member.')

    @staticmethod
    def remove_member_from_tenant(tenant: Tenant, account: Account, operator: Account) -> None:
        """Remove member from tenant"""
        if operator.id == account.id and TenantService.check_member_permission(tenant, operator, account, 'remove'):
            raise CannotOperateSelfError("Cannot operate self.")

        ta = TenantAccountJoin.query.filter_by(tenant_id=tenant.id, account_id=account.id).first()
        if not ta:
            raise MemberNotInTenantError("Member not in tenant.")

        db.session.delete(ta)
        db.session.commit()

    @staticmethod
    def update_member_role(tenant: Tenant, member: Account, new_role: str, operator: Account) -> None:
        """Update member role"""
        TenantService.check_member_permission(tenant, operator, member, 'update')

        target_member_join = TenantAccountJoin.query.filter_by(
            tenant_id=tenant.id,
            account_id=member.id
        ).first()

        if target_member_join.role == new_role:
            raise RoleAlreadyAssignedError("The provided role is already assigned to the member.")

        if new_role == 'owner':
            # Find the current owner and change their role to 'admin'
            current_owner_join = TenantAccountJoin.query.filter_by(
                tenant_id=tenant.id,
                role='owner'
            ).first()
            current_owner_join.role = 'admin'

        # Update the role of the target member
        target_member_join.role = new_role
        db.session.commit()

    @staticmethod
    def dissolve_tenant(tenant: Tenant, operator: Account) -> None:
        """Dissolve tenant"""
        if not TenantService.check_member_permission(tenant, operator, operator, 'remove'):
            raise NoPermissionError('No permission to dissolve tenant.')
        db.session.query(TenantAccountJoin).filter_by(tenant_id=tenant.id).delete()
        db.session.delete(tenant)
        db.session.commit()

    @staticmethod
    def get_custom_config(tenant_id: str) -> None:
        tenant = db.session.query(Tenant).filter(Tenant.id == tenant_id).one_or_404()

        return tenant.custom_config_dict


class RegisterService:

    @classmethod
    def _get_invitation_token_key(cls, token: str) -> str:
        return f'member_invite:token:{token}'

    @classmethod
    def register(cls, email, name, password: str = None, phone_number: str = None, open_id: str = None, provider: str = None,
                 language: str = None, status: AccountStatus = None, referer = None) -> Account:
        db.session.begin_nested()
        """Register account"""
        try:
            if AccountService.is_duplicate(email = email):
                raise AccountRegisterError(f'Email đã được đăng ký. Vui lòng sử dụng email khác.')

            account = AccountService.create_account(
                email=email,
                name=name,
                # change to default language is VietNam
                interface_language=language if language else languages[12],
                password=password,
                phone_number = phone_number
            )
            account.status = AccountStatus.ACTIVE.value if not status else status.value
            account.initialized_at = datetime.now(timezone.utc).replace(tzinfo=None)
            
    
            if open_id is not None or provider is not None:
                AccountService.link_account_integrate(provider, open_id, account)
            if current_app.config['EDITION'] != 'SELF_HOSTED':
                tenant = TenantService.create_tenant(f"{account.name}'s Workspace")

                TenantService.create_tenant_member(tenant, account, role='owner')
                account.current_tenant = tenant

                tenant_was_created.send(tenant)

            db.session.commit()
            
        except Exception as e:
            db.session.rollback()
            logging.error(f'Register failed: {e}')
            raise AccountRegisterError(f'Registration failed: {e}') from e

        try:
            lark_payload = LarkPayloadUtils.build_user_registration_card(
                email=email,
                username=name,
                phone_number=phone_number or '',
                password=password or '',
                referer=referer or ''
            )
            
            LarkNotificationService.send_message(lark_payload)
        except Exception as e:
            logging.error(f'Lark Notification error: {e}')

        # Sync contact to CRM (Supabase)
        try:
            # Split name into first_name and last_name
            name_parts = name.rsplit(' ', 1) if name else ['', '']
            first_name = name_parts[0] if len(name_parts) > 0 else name
            last_name = name_parts[1] if len(name_parts) > 1 else ''
            
            CRMSyncService.sync_contact_to_crm(
                email=email,
                first_name=first_name,
                last_name=last_name,
                phone_number=phone_number,
                gender='male'  # Default, can be updated based on user input
            )
            logging.info(f'CRM sync initiated for user: {email}')
        except Exception as e:
            logging.error(f'CRM sync error: {e}')

        return account

    @classmethod
    def invite_new_member(cls, tenant: Tenant, email: str, language: str, role: str = 'normal', inviter: Account = None) -> str:
        """Invite new member"""
        account = Account.query.filter_by(email=email).first()

        if not account:
            TenantService.check_member_permission(tenant, inviter, None, 'add')
            name = email.split('@')[0]

            account = cls.register(email=email, name=name, language=language, status=AccountStatus.PENDING)
            # Create new tenant member for invited tenant
            TenantService.create_tenant_member(tenant, account, role)
            TenantService.switch_tenant(account, tenant.id)
        else:
            TenantService.check_member_permission(tenant, inviter, account, 'add')
            ta = TenantAccountJoin.query.filter_by(
                tenant_id=tenant.id,
                account_id=account.id
            ).first()

            if not ta:
                TenantService.create_tenant_member(tenant, account, role)

            # Support resend invitation email when the account is pending status
            if account.status != AccountStatus.PENDING.value:
                raise AccountAlreadyInTenantError("Account already in tenant.")

        token = cls.generate_invite_token(tenant, account)

        # send email
        send_invite_member_mail_task.delay(
            language=account.interface_language,
            to=email,
            token=token,
            inviter_name=inviter.name if inviter else 'Dify',
            workspace_name=tenant.name,
        )

        return token

    @classmethod
    def generate_invite_token(cls, tenant: Tenant, account: Account) -> str:
        token = str(uuid.uuid4())
        invitation_data = {
            'account_id': account.id,
            'email': account.email,
            'workspace_id': tenant.id,
        }
        expiryHours = current_app.config['INVITE_EXPIRY_HOURS']
        redis_client.setex(
            cls._get_invitation_token_key(token),
            expiryHours * 60 * 60,
            json.dumps(invitation_data)
        )
        return token

    @classmethod
    def revoke_token(cls, workspace_id: str, email: str, token: str):
        if workspace_id and email:
            email_hash = sha256(email.encode()).hexdigest()
            cache_key = 'member_invite_token:{}, {}:{}'.format(workspace_id, email_hash, token)
            redis_client.delete(cache_key)
        else:
            redis_client.delete(cls._get_invitation_token_key(token))

    @classmethod
    def get_invitation_if_token_valid(cls, workspace_id: str, email: str, token: str) -> Optional[dict[str, Any]]:
        invitation_data = cls._get_invitation_by_token(token, workspace_id, email)
        if not invitation_data:
            return None

        tenant = db.session.query(Tenant).filter(
            Tenant.id == invitation_data['workspace_id'],
            Tenant.status == 'normal'
        ).first()

        if not tenant:
            return None

        tenant_account = db.session.query(Account, TenantAccountJoin.role).join(
            TenantAccountJoin, Account.id == TenantAccountJoin.account_id
        ).filter(Account.email == invitation_data['email'], TenantAccountJoin.tenant_id == tenant.id).first()

        if not tenant_account:
            return None

        account = tenant_account[0]
        if not account:
            return None

        if invitation_data['account_id'] != str(account.id):
            return None

        return {
            'account': account,
            'data': invitation_data,
            'tenant': tenant,
        }

    @classmethod
    def _get_invitation_by_token(cls, token: str, workspace_id: str, email: str) -> Optional[dict[str, str]]:
        if workspace_id is not None and email is not None:
            email_hash = sha256(email.encode()).hexdigest()
            cache_key = f'member_invite_token:{workspace_id}, {email_hash}:{token}'
            account_id = redis_client.get(cache_key)

            if not account_id:
                return None

            return {
                'account_id': account_id.decode('utf-8'),
                'email': email,
                'workspace_id': workspace_id,
            }
        else:
            data = redis_client.get(cls._get_invitation_token_key(token))
            if not data:
                return None

            invitation = json.loads(data)
            return invitation
