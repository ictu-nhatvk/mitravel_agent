from functools import wraps

from flask import request
from flask_restful import Resource
from werkzeug.exceptions import BadRequest, NotFound, Unauthorized

from controllers.web.error import WebSSOAuthRequiredError
from extensions.ext_database import db
from libs.passport import PassportService
from models.model import App, EndUser, Site
from services.feature_service import FeatureService


def validate_jwt_token(view=None):
    def decorator(view):
        @wraps(view)
        def decorated(*args, **kwargs):
            app_model, end_user = decode_jwt_token()

            return view(app_model, end_user, *args, **kwargs)
        return decorated
    if view:
        return decorator(view)
    return decorator


def decode_jwt_token():
    system_features = FeatureService.get_system_features()

    try:
        auth_header = request.headers.get('Authorization')
        if auth_header is None:
            raise Unauthorized('Authorization header is missing.')

        if ' ' not in auth_header:
            raise Unauthorized('Invalid Authorization header format. Expected \'Bearer <api-key>\' format.')

        auth_scheme, tk = auth_header.split(None, 1)
        auth_scheme = auth_scheme.lower()

        if auth_scheme != 'bearer':
            raise Unauthorized('Invalid Authorization header format. Expected \'Bearer <api-key>\' format.')
        
        # Chỉ thử Keycloak token nếu có X-App-Code header VÀ Keycloak đã được bật
        # Vì Keycloak token cần app_code để tìm app, còn PassportService token đã chứa app_code trong payload
        app_code_from_header = request.headers.get('X-App-Code')
        
        # Check if Keycloak is enabled
        from flask import current_app
        enable_keycloak = current_app.config.get('ENABLE_KEYCLOAK', False)
        
        if app_code_from_header and enable_keycloak:
            # Thử Keycloak token trước (chỉ khi có X-App-Code header VÀ Keycloak enabled)
            try:
                from libs.keycloak_auth import get_keycloak_user_from_token
                from services.keycloak_user_sync import sync_keycloak_user
                from werkzeug.exceptions import Unauthorized as KeycloakUnauthorized
                import httpx
                from flask import g
                
                payload = get_keycloak_user_from_token(tk)
                keycloak_id = payload.get('sub')
                
                if keycloak_id:
                    g.keycloak_user = {
                        "sub": payload.get("sub"),
                        "email": payload.get("email"),
                        "username": payload.get("preferred_username"),
                        "given_name": payload.get("given_name"),
                        "family_name": payload.get("family_name"),
                        "name": payload.get("name"),
                        "roles": payload.get("realm_access", {}).get("roles", []),
                    }
                    
                    account = sync_keycloak_user()
                    
                    if account and account.current_tenant:
                        tenant_id = account.current_tenant.id
                        
                        # Tìm app_model theo app_code và tenant_id
                        app_model = db.session.query(App).filter(
                            App.tenant_id == tenant_id
                        ).join(Site).filter(
                            Site.code == app_code_from_header,
                            Site.status == 'normal'
                        ).first()
                        
                        if not app_model or app_model.status != 'normal' or not app_model.enable_site:
                            raise NotFound()
                        
                        # Tìm hoặc tạo EndUser từ Keycloak user
                        end_user = db.session.query(EndUser).filter(
                            EndUser.tenant_id == tenant_id,
                            EndUser.app_id == app_model.id,
                            EndUser.external_user_id == keycloak_id
                        ).first()
                        
                        if not end_user:
                            end_user = EndUser(
                                tenant_id=tenant_id,
                                app_id=app_model.id,
                                type='api',
                                external_user_id=keycloak_id,
                                name=payload.get('name') or payload.get('preferred_username') or payload.get('email'),
                                is_anonymous=False,
                                session_id=f"keycloak_{keycloak_id}"
                            )
                            db.session.add(end_user)
                            db.session.commit()
                        
                        # Tạo decoded object giống PassportService token
                        decoded = {
                            'app_id': app_model.id,
                            'app_code': app_code_from_header,
                            'end_user_id': end_user.id,
                            'token_source': 'sso'
                        }
                        
                        _validate_web_sso_token(decoded, system_features)
                        
                        return app_model, end_user
            except KeycloakUnauthorized:
                raise
            except (httpx.RequestError, ConnectionError, TimeoutError) as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(f"Keycloak unavailable, falling back to PassportService: {str(e)}")
            except Exception as e:
                import logging
                from libs.keycloak_jwks import get_jwks_url
                
                logger = logging.getLogger(__name__)
                try:
                    get_jwks_url()
                    logger.warning(f"Keycloak verification failed, falling back to PassportService: {str(e)}")
                except ValueError:
                    pass
        
        # Fallback về PassportService (khi không có X-App-Code header hoặc Keycloak fail)
        decoded = PassportService().verify(tk)
        app_code = decoded.get('app_code')
        app_model = db.session.query(App).filter(App.id == decoded['app_id']).first()
        site = db.session.query(Site).filter(Site.code == app_code).first()
        if not app_model:
            raise NotFound()
        if not app_code or not site:
            raise BadRequest('Site URL is no longer valid.')
        if app_model.enable_site is False:
            raise BadRequest('Site is disabled.')
        end_user = db.session.query(EndUser).filter(EndUser.id == decoded['end_user_id']).first()
        if not end_user:
            raise NotFound()

        _validate_web_sso_token(decoded, system_features)

        return app_model, end_user
    except Unauthorized as e:
        if system_features.sso_enforced_for_web:
            raise WebSSOAuthRequiredError()

        raise Unauthorized(e.description)


def _validate_web_sso_token(decoded, system_features):
    # Check if SSO is enforced for web, and if the token source is not SSO, raise an error and redirect to SSO login
    if system_features.sso_enforced_for_web:
        source = decoded.get('token_source')
        if not source or source != 'sso':
            raise WebSSOAuthRequiredError()

    # Check if SSO is not enforced for web, and if the token source is SSO, raise an error and redirect to normal passport login
    if not system_features.sso_enforced_for_web:
        source = decoded.get('token_source')
        if source and source == 'sso':
            raise Unauthorized('sso token expired.')


class WebApiResource(Resource):
    method_decorators = [validate_jwt_token]
