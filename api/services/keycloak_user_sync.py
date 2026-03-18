import logging
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.exc import IntegrityError

from flask import g, current_app
from extensions.ext_database import db
from models.account import Account, AccountStatus, TenantAccountJoin
from services.account_service import AccountService, TenantService

logger = logging.getLogger(__name__)


def sync_keycloak_user() -> Account:
    if not hasattr(g, 'keycloak_user'):
        raise ValueError("keycloak_user not found in Flask g object")
    
    kc_user = g.keycloak_user
    keycloak_id = kc_user.get('sub')
    email = kc_user.get('email')
    username = kc_user.get('username') or kc_user.get('preferred_username')
    name = kc_user.get('name') or username or email.split('@')[0] if email else 'User'
    
    if not keycloak_id:
        raise ValueError("Keycloak user ID (sub) not found in token")
    
    if not email:
        raise ValueError("Email not found in Keycloak token")
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            account = Account.query.filter_by(keycloak_id=keycloak_id).with_for_update().first()
            
            if account:
                if account.email != email:
                    email_conflict = Account.query.filter_by(email=email).first()
                    if not (email_conflict and email_conflict.id != account.id):
                        account.email = email
                
                if name and account.name != name:
                    account.name = name
            else:
                account = Account.query.filter_by(email=email).with_for_update().first()
                
                if account:
                    # Update keycloak_id regardless of previous value
                    # This handles the case where Keycloak user was deleted and recreated with same email
                    if account.keycloak_id != keycloak_id:
                        logger.info(
                            f"Updating keycloak_id for email {email}: "
                            f"{account.keycloak_id or 'None'} -> {keycloak_id}"
                        )
                        account.keycloak_id = keycloak_id
                    
                    if name and account.name != name:
                        account.name = name
                
                if not account:
                    account = AccountService.create_account(
                        email=email,
                        name=name,
                        interface_language='en-US',
                        password=None,
                        phone_number=None
                    )
                    account.keycloak_id = keycloak_id
                    account.status = AccountStatus.ACTIVE.value
                    account.initialized_at = datetime.now(timezone.utc).replace(tzinfo=None)
                    db.session.add(account)
            
            account.last_login_at = datetime.now(timezone.utc).replace(tzinfo=None)
            account.last_active_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.session.commit()
            break
            
        except IntegrityError as e:
            db.session.rollback()
            if attempt < max_retries - 1:
                continue
            else:
                account = Account.query.filter_by(keycloak_id=keycloak_id).first()
                if account:
                    account.last_login_at = datetime.now(timezone.utc).replace(tzinfo=None)
                    account.last_active_at = datetime.now(timezone.utc).replace(tzinfo=None)
                    db.session.commit()
                    break
                else:
                    raise
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error syncing account: {str(e)}")
            raise
    
    # Tạo tenant cho account mới (SELF_HOSTED mode)
    if current_app.config.get('EDITION') == 'SELF_HOSTED':
        # Check xem account đã có tenant chưa
        tenant_join = TenantAccountJoin.query.filter_by(account_id=account.id).first()
        
        if not tenant_join:
            # Tài khoản chưa thuộc tenant nào -> tạo tenant riêng và làm owner
            # create_owner_tenant_if_not_exist sử dụng Redis lock để tránh race condition
            TenantService.create_owner_tenant_if_not_exist(account)
    
    current_tenant_join = TenantAccountJoin.query.filter_by(account_id=account.id, current=True).first()
    if current_tenant_join:
        account.current_tenant_id = current_tenant_join.tenant_id
    else:
        first_tenant_join = TenantAccountJoin.query.filter_by(account_id=account.id).first()
        if first_tenant_join:
            first_tenant_join.current = True
            account.current_tenant_id = first_tenant_join.tenant_id
            db.session.commit()
    
    g.user = account
    g.keycloak_user_id = keycloak_id
    
    return account


def get_keycloak_user_account() -> Optional[Account]:
    return g.user if hasattr(g, 'user') else None

