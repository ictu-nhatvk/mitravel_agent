import json
from functools import wraps

from flask import abort, current_app, request
from flask_login import current_user

from controllers.console.workspace.error import AccountNotInitializedError
from services.feature_service import FeatureService
from services.operation_service import OperationService
from libs.helper import verify_recaptcha


def account_initialization_required(view):
    @wraps(view)
    def decorated(*args, **kwargs):
        # check account initialization
        account = current_user

        if account.status == 'uninitialized':
            raise AccountNotInitializedError()

        return view(*args, **kwargs)

    return decorated


def role_required(modify: bool = False):
    """
    Decorator kiểm tra quyền truy cập admin dashboard dựa trên system role của user.

    Args:
        modify: False = viewer trở lên (chỉ xem), True = admin trở lên (tạo/sửa/xóa)

    Levels: superAdmin=3, admin=2, viewer=1, normal=0

    Usage:
        @role_required()             # viewer+ có thể truy cập (xem)
        @role_required(modify=True)  # admin+ mới có thể truy cập (tạo/sửa/xóa)
    """
    def decorator(view):
        @wraps(view)
        def decorated(*args, **kwargs):
            from models.account import AccountRole

            user = current_user

            if modify:
                if not AccountRole.can_modify(user.role):
                    abort(403, "Bạn không có quyền thực hiện thao tác này. Yêu cầu quyền Admin.")
            else:
                if not AccountRole.can_access_admin(user.role):
                    abort(403, "Bạn không có quyền truy cập chức năng này.")

            return view(*args, **kwargs)

        return decorated
    return decorator


def only_edition_cloud(view):
    @wraps(view)
    def decorated(*args, **kwargs):
        if current_app.config['EDITION'] != 'CLOUD':
            abort(404)

        return view(*args, **kwargs)

    return decorated


def only_edition_self_hosted(view):
    @wraps(view)
    def decorated(*args, **kwargs):
        if current_app.config['EDITION'] != 'SELF_HOSTED':
            abort(404)

        return view(*args, **kwargs)

    return decorated


def cloud_edition_billing_resource_check(resource: str,
                                         error_msg: str = "You have reached the limit of your subscription."):
    """Neutralized - billing feature disabled. Decorator now passes through."""
    def interceptor(view):
        @wraps(view)
        def decorated(*args, **kwargs):
            # Billing disabled - check can_replace_logo for workspace_custom only
            if resource == 'workspace_custom':
                features = FeatureService.get_features(current_user.current_tenant_id)
                if not features.can_replace_logo:
                    abort(403, error_msg)
            return view(*args, **kwargs)
        return decorated
    return interceptor


def cloud_edition_billing_knowledge_limit_check(resource: str,
                                                error_msg: str = "To unlock this feature and elevate your Dify experience, please upgrade to a paid plan."):
    """Neutralized - billing feature disabled. Decorator now passes through."""
    def interceptor(view):
        @wraps(view)
        def decorated(*args, **kwargs):
            return view(*args, **kwargs)
        return decorated
    return interceptor


def cloud_utm_record(view):
    """Neutralized - billing feature disabled. UTM recording disabled."""
    @wraps(view)
    def decorated(*args, **kwargs):
        return view(*args, **kwargs)
    return decorated


def recaptcha_required(view):
    @wraps(view)
    def decorated(*args, **kwargs):
        token = request.json.get("recaptcha_token") or request.form.get("recaptcha_token")

        if not token:
            return {
                "code": "missing_recaptcha_token",
                "message": "Recaptcha token is required."
            }, 400

        if not verify_recaptcha(token):
            return {
                "code": "invalid_recaptcha",
                "message": "Recaptcha verification failed."
            }, 403

        return view(*args, **kwargs)

    return decorated