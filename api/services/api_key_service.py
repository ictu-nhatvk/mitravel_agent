"""API Key Service"""
import logging

from extensions.ext_database import db
from models.account import Account, TenantAccountJoin
from models.model import ApiToken

logger = logging.getLogger(__name__)


class ApiKeyService:
    """Service for API key operations"""

    @staticmethod
    def verify_email_in_workspace(api_key: str, email: str) -> dict:
        """
        Verify if an email belongs to a workspace associated with the API key

        Args:
            api_key: The API key token
            email: The email to verify

        Returns:
            dict with keys:
                - is_member: bool
                - email: str
                - user_name: str or None
                - message: str

        Raises:
            ValueError: If API key or workspace not found
        """
        # Find the API token
        api_token = db.session.query(ApiToken).filter(
            ApiToken.token == api_key
        ).first()

        if not api_token:
            raise ValueError("Invalid API key")

        tenant_id = api_token.tenant_id

        if not tenant_id:
            raise ValueError("API key is not associated with a workspace")

        # Check if the email belongs to any user in this tenant
        user_in_tenant = db.session.query(Account).join(
            TenantAccountJoin,
            Account.id == TenantAccountJoin.account_id
        ).filter(
            Account.email == email,
            TenantAccountJoin.tenant_id == tenant_id
        ).first()

        if user_in_tenant:
            return {
                'is_member': True,
                'email': email,
                'user_name': user_in_tenant.name,
                'message': 'User is a member of the workspace'
            }
        else:
            return {
                'is_member': False,
                'email': email,
                'user_name': None,
                'message': 'User is not a member of the workspace'
            }
