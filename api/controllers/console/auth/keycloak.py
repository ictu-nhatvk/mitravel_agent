from flask import g, jsonify
from flask_restful import Resource

from libs.keycloak_auth import keycloak_protected
from services.keycloak_user_sync import sync_keycloak_user
from .. import api


class KeycloakMeApi(Resource):
    """Get current user information from Keycloak token."""
    
    @keycloak_protected()
    def get(self):
        """Get current authenticated user info."""
        # Sync user to database
        account = sync_keycloak_user()
        
        return {
            'result': 'success',
            'data': {
                'id': str(account.id),
                'email': account.email,
                'name': account.name,
                'keycloak_id': account.keycloak_id,
                'keycloak_user': g.keycloak_user,
                'current_tenant_id': str(account.current_tenant_id) if hasattr(account, 'current_tenant_id') else None,
            }
        }


api.add_resource(KeycloakMeApi, '/keycloak/me')

