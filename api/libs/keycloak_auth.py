import logging
from functools import wraps
from typing import Dict, Any

from flask import request, g, jsonify, current_app
import jwt
from jwt import InvalidTokenError
from werkzeug.exceptions import Unauthorized

from libs.keycloak_jwks import get_jwks, get_issuer

logger = logging.getLogger(__name__)


def get_keycloak_user_from_token(token: str, retry_with_fresh_jwks: bool = True) -> Dict[str, Any]:
    def _verify_token(jwks_data: Dict[str, Any]) -> Dict[str, Any]:
        issuer = get_issuer()
        client_id = current_app.config.get('KEYCLOAK_CLIENT_ID')
        
        # Get unverified header to find the key ID
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")
        
        # Find matching key in JWKS
        rsa_key = None
        for key in jwks_data.get("keys", []):
            if key["kid"] == kid:
                # Convert JWK to RSA public key
                rsa_key = jwt.algorithms.RSAAlgorithm.from_jwk(key)
                break
        
        if not rsa_key:
            raise InvalidTokenError("Unable to find appropriate key in JWKS")
        
        # Prepare decode options
        decode_options = {
            "verify_signature": True,
            "verify_iss": True,
            "verify_exp": True,
            "verify_aud": bool(client_id)
        }
        
        # Allow 60 seconds clock skew between Keycloak and backend servers
        clock_skew_leeway = 60
        
        if client_id:
            return jwt.decode(
                token, 
                rsa_key, 
                algorithms=["RS256"], 
                audience=client_id, 
                issuer=issuer, 
                options=decode_options,
                leeway=clock_skew_leeway
            )
        else:
            return jwt.decode(
                token, 
                rsa_key, 
                algorithms=["RS256"], 
                issuer=issuer, 
                options=decode_options,
                leeway=clock_skew_leeway
            )
    
    try:
        jwks = get_jwks(force_refresh=False, use_cache_on_error=True)
        return _verify_token(jwks)
        
    except (InvalidTokenError, ValueError) as e:
        if retry_with_fresh_jwks:
            logger.warning(f"JWT verification failed, retrying with fresh JWKS: {str(e)}")
            try:
                from libs.keycloak_jwks import clear_jwks_cache
                clear_jwks_cache()
                fresh_jwks = get_jwks(force_refresh=True, use_cache_on_error=False)
                return _verify_token(fresh_jwks)
            except Exception:
                raise Unauthorized(f"Invalid or expired token: {str(e)}")
        else:
            raise Unauthorized(f"Invalid or expired token: {str(e)}")
    except Exception as e:
        logger.error(f"Error verifying Keycloak token: {str(e)}")
        raise Unauthorized(f"Token verification failed: {str(e)}")


def keycloak_protected():
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            
            if not auth_header or not auth_header.startswith("Bearer "):
                return jsonify({"code": "unauthorized", "message": "Invalid Authorization header"}), 401
            
            token = auth_header.split(" ")[1]
            if not token:
                return jsonify({"code": "unauthorized", "message": "Missing token"}), 401
            
            try:
                payload = get_keycloak_user_from_token(token)
                
                g.keycloak_user = {
                    "sub": payload.get("sub"),
                    "email": payload.get("email"),
                    "username": payload.get("preferred_username"),
                    "given_name": payload.get("given_name"),
                    "family_name": payload.get("family_name"),
                    "name": payload.get("name"),
                    "roles": payload.get("realm_access", {}).get("roles", []),
                    "client_roles": payload.get("resource_access", {}).get(
                        current_app.config.get('KEYCLOAK_CLIENT_ID') or payload.get("aud", ""), {}
                    ).get("roles", []),
                }
                
            except Unauthorized as e:
                return jsonify({"code": "unauthorized", "message": str(e.description)}), 401
            except Exception as e:
                logger.error(f"Authentication error: {str(e)}")
                return jsonify({"code": "unauthorized", "message": "Authentication failed"}), 401
            
            return fn(*args, **kwargs)
        return wrapper
    return decorator
