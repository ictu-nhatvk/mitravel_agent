import logging
import time
from typing import Dict, Any, Optional

import httpx
from flask import current_app

logger = logging.getLogger(__name__)

_jwks_cache: Optional[Dict[str, Any]] = None
_jwks_url: Optional[str] = None
_jwks_cache_time: Optional[float] = None
JWKS_CACHE_TTL = 3600


def get_jwks_url() -> str:
    """Get JWKS URL from Keycloak configuration."""
    server_url = current_app.config.get('KEYCLOAK_SERVER_URL', '').rstrip('/')
    realm = current_app.config.get('KEYCLOAK_REALM', '')
    
    if not server_url or not realm:
        raise ValueError("KEYCLOAK_SERVER_URL and KEYCLOAK_REALM must be configured")
    
    return f"{server_url}/realms/{realm}/protocol/openid-connect/certs"


def get_jwks(force_refresh: bool = False, use_cache_on_error: bool = True) -> Dict[str, Any]:
    global _jwks_cache, _jwks_url, _jwks_cache_time
    
    current_jwks_url = get_jwks_url()
    current_time = time.time()
    
    if (not force_refresh and 
        _jwks_cache is not None and 
        _jwks_url == current_jwks_url and
        _jwks_cache_time is not None and
        (current_time - _jwks_cache_time) < JWKS_CACHE_TTL):
        return _jwks_cache
    
    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(current_jwks_url)
            response.raise_for_status()
            jwks_data = response.json()
        
        _jwks_cache = jwks_data
        _jwks_url = current_jwks_url
        _jwks_cache_time = current_time
        
        return jwks_data
        
    except httpx.HTTPError as e:
        logger.error(f"Failed to fetch JWKS: {str(e)}")
        
        if (use_cache_on_error and 
            _jwks_cache is not None and 
            _jwks_url == current_jwks_url and
            _jwks_cache_time is not None and
            (current_time - _jwks_cache_time) < 86400):
            logger.warning("Using stale cached JWKS")
            return _jwks_cache
        
        raise
    except Exception as e:
        logger.error(f"Error processing JWKS: {str(e)}")
        
        if (use_cache_on_error and 
            _jwks_cache is not None and 
            _jwks_url == current_jwks_url):
            return _jwks_cache
        
        raise


def get_issuer() -> str:
    """Get the issuer URL for JWT verification."""
    server_url = current_app.config.get('KEYCLOAK_SERVER_URL', '').rstrip('/')
    realm = current_app.config.get('KEYCLOAK_REALM', '')
    
    if not server_url or not realm:
        raise ValueError("KEYCLOAK_SERVER_URL and KEYCLOAK_REALM must be configured")
    
    return f"{server_url}/realms/{realm}"


def clear_jwks_cache():
    global _jwks_cache, _jwks_url, _jwks_cache_time
    _jwks_cache = None
    _jwks_url = None
    _jwks_cache_time = None

