from functools import wraps
from services.tenant_quota_service import TenantQuotaService
from models.model import App, InstalledApp
from controllers.console.app.error import AppNotFoundError
from libs.exception import WorkspaceCurrentlyExpiredError, WorkspaceCurrentlyQuotaExceededError
from itertools import chain
from typing import Optional

def tenant_quota_check(view):
    @wraps(view)
    def decorated(*args, **kwargs):
        app_model: Optional[App] = None

        for obj in chain(args, kwargs.values()):
            if isinstance(obj, App):
                app_model = obj
                break
            if isinstance(obj, InstalledApp):
                app_model = getattr(obj, "app", None)
                if app_model:
                    break

        if app_model is None or app_model.is_deleted:
            raise AppNotFoundError()

        tenant_quota = TenantQuotaService.get_quota(app_model.tenant_id)
        if tenant_quota.is_expired:
            raise WorkspaceCurrentlyExpiredError()
        
        if tenant_quota.remaining_messages < 1 or tenant_quota.remaining_tokens < 1:
            raise WorkspaceCurrentlyQuotaExceededError()

        # Consider making this atomic in the service layer if concurrent calls are possible
        TenantQuotaService.deduct_quota(
            tenant_quota=tenant_quota,
            key="remaining_messages",
            amount=1,
        )

        return view(*args, **kwargs)

    return decorated
