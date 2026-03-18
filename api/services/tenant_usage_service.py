from models.account import TenantUsage, Tenant
from extensions.ext_database import db
from typing import Optional
from datetime import datetime, timezone


class TenantUsageService:
    @classmethod
    def get_usage(cls, tenant_id: str) -> TenantUsage:
        """
        Lấy thông tin usage của tenant. Nếu chưa có thì tạo mới.
        
        :param tenant_id: ID của tenant
        :return: TenantUsage object
        """
        usage = TenantUsage.query.filter_by(tenant_id=tenant_id).first()
        if not usage:
            usage = cls.create_usage(tenant_id)
        return usage

    @classmethod
    def create_usage(cls, tenant_id: str) -> TenantUsage:
        """
        Tạo mới TenantUsage cho tenant.
        
        :param tenant_id: ID của tenant
        :return: TenantUsage object
        """
        # Kiểm tra tenant có tồn tại không
        tenant = Tenant.query.filter_by(id=tenant_id).first()
        if not tenant:
            raise ValueError(f"Tenant not found for tenant_id={tenant_id}")
        
        # Kiểm tra đã có usage chưa
        existing_usage = TenantUsage.query.filter_by(tenant_id=tenant_id).first()
        if existing_usage:
            raise ValueError(f"TenantUsage already exists for tenant_id={tenant_id}")
        
        usage = TenantUsage(
            tenant_id=tenant_id,
            used_message=0,
            used_token=0
        )
        db.session.add(usage)
        db.session.commit()
        return usage

    @classmethod
    def increment_message(cls, tenant_id: str, amount: int = 1):
        """
        Tăng số lượng message đã sử dụng.
        
        :param tenant_id: ID của tenant
        :param amount: Số lượng message cần tăng (mặc định 1)
        """
        usage = cls.get_usage(tenant_id)
        usage.used_message += amount
        usage.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.session.commit()

    @classmethod
    def increment_token(cls, tenant_id: str, amount: int):
        """
        Tăng số lượng token đã sử dụng.
        
        :param tenant_id: ID của tenant
        :param amount: Số lượng token cần tăng
        """
        usage = cls.get_usage(tenant_id)
        usage.used_token += amount
        usage.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.session.commit()

    @classmethod
    def increment_usage(cls, tenant_id: str, message_amount: int = 1, token_amount: int = 0):
        """
        Tăng cả message và token cùng lúc.
        
        :param tenant_id: ID của tenant
        :param message_amount: Số lượng message cần tăng (mặc định 1)
        :param token_amount: Số lượng token cần tăng (mặc định 0)
        """
        usage = cls.get_usage(tenant_id)
        usage.used_message += message_amount
        usage.used_token += token_amount
        usage.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.session.commit()

    @classmethod
    def reset_usage(cls, tenant_id: str):
        """
        Reset về 0 cho cả message và token.
        
        :param tenant_id: ID của tenant
        """
        usage = cls.get_usage(tenant_id)
        usage.used_message = 0
        usage.used_token = 0
        usage.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.session.commit()

    @classmethod
    def set_usage(cls, tenant_id: str, used_message: Optional[int] = None, used_token: Optional[int] = None):
        """
        Set giá trị usage cụ thể.
        
        :param tenant_id: ID của tenant
        :param used_message: Giá trị message muốn set (None nếu không muốn thay đổi)
        :param used_token: Giá trị token muốn set (None nếu không muốn thay đổi)
        """
        usage = cls.get_usage(tenant_id)
        if used_message is not None:
            usage.used_message = used_message
        if used_token is not None:
            usage.used_token = used_token
        usage.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.session.commit()

    @classmethod
    def get_usage_by_tenant_id(cls, tenant_id: str) -> Optional[TenantUsage]:
        """
        Lấy usage theo tenant_id (không tự động tạo nếu chưa có).
        
        :param tenant_id: ID của tenant
        :return: TenantUsage object hoặc None nếu không tìm thấy
        """
        return TenantUsage.query.filter_by(tenant_id=tenant_id).first()

