from models.account import TenantPlan, TenantQuota, Tenant
from extensions.ext_database import db
from typing import Optional
from datetime import datetime, timedelta, timezone

class TenantQuotaService:
    @classmethod
    def get_quota(cls, tenant_id:str) -> TenantQuota:
        quota = TenantQuota.query.filter_by(tenant_id=tenant_id).first()
        if not quota:
            raise ValueError(f"TenantQuota not found for tenant_id={tenant_id}")
        return quota

    @classmethod
    def deduct_quota(cls, tenant_quota: TenantQuota, key: str, amount: int = 1):
        """
        Trừ quota
        key: 'messages', 'tokens', 'members', 'apps', 'datasets', ...
        amount: số lượng cần trừ
        """
        current = getattr(tenant_quota, key, None)
        if current is None:
            raise ValueError(f"Quota key '{key}' not found")

        if current < amount:
            raise ValueError(f"Quota exceeded for {key}: remaining={current}, required={amount}")
        setattr(tenant_quota, key, current - amount)
        db.session.commit()

    @classmethod
    def restore_quota(cls, tenant_id: str, key: str, amount: int = 1):
        """
        Khôi phục quota
        """
        tenant_quota = cls.get_quota(tenant_id)
        current = getattr(tenant_quota, key, None)
        if current is None:
            raise ValueError(f"Quota key '{key}' not found")
        setattr(tenant_quota, key, current + amount)
        db.session.commit()

    @staticmethod
    def create_tenant_quota_from_plan(tenant_id: str, plan_id: Optional[str] = None, plan_details: Optional[dict] = None) -> TenantQuota:
        """Create and assign a TenantQuota for a tenant based on a TenantPlan."""
        from models.account import StringUUID
        
        # Normalize plan_id: convert empty string to None
        if plan_id and isinstance(plan_id, str) and plan_id.strip() == '':
            plan_id = None
        
        
        query = db.session.query(TenantPlan)
        if plan_id is None:
            query = query.filter(TenantPlan.is_default == True)
        else:

            # Try to find plan by ID
            query = query.filter(TenantPlan.id == plan_id)


        tenant_plan: TenantPlan = query.one_or_none()
        if not tenant_plan:
            raise ValueError('Tenant plan not found.')
        
        # Use provided plan_details if available, otherwise use plan's default details
        if plan_details:
            details = {**(tenant_plan.details or {}), **plan_details}
        else:
            details = tenant_plan.details or {}
        MONTHLY_DEFAULT_DURATION_DAYS = 30
        duration_days = int(details.get('duration_days', MONTHLY_DEFAULT_DURATION_DAYS))

        now = datetime.now(timezone.utc)
        remaining_messages = int(details.get('max_messages_per_month', 0) or 0)
        remaining_tokens = int(details.get('max_tokens_per_month', 0) or 0)

        # Check existing quota
        exist_tenant_quota = db.session.query(TenantQuota).filter(TenantQuota.tenant_id == tenant_id).first()

        tenant_quota: TenantQuota
        # assign plan_id to tenant record (use the actual plan id)
        db.session.query(Tenant).filter(Tenant.id == tenant_id).update({"plan_id": tenant_plan.id})
        db.session.flush()  # Ensure the update is applied before continuing

        if exist_tenant_quota:
            # Only update plan_details on existing quota (do not reset counters/dates)
            exist_tenant_quota.plan_details = details
            db.session.add(exist_tenant_quota)
            tenant_quota = exist_tenant_quota
        else:
            tenant_quota = TenantQuota(
            tenant_id=tenant_id,
            remaining_messages=remaining_messages,
            remaining_tokens=remaining_tokens,
            plan_details=details,
            expiry_date=now + timedelta(days=duration_days),
            activation_date=now
            )
            db.session.add(tenant_quota)
        
        db.session.commit()

        return tenant_quota
