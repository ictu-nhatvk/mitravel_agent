import urllib.parse
from dataclasses import dataclass
from typing import Optional, Dict, Any
import json 
import requests
import base64
import logging
@dataclass
class OAuthUserInfo:
    id: str
    name: str
    email: str


class OAuth:
    def __init__(self, client_id: str, client_secret: str, redirect_uri: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri

    def get_authorization_url(self):
        raise NotImplementedError()

    def get_access_token(self, code: str):
        raise NotImplementedError()

    def get_raw_user_info(self, token: str):
        raise NotImplementedError()

    def get_user_info(self, token: str) -> OAuthUserInfo:
        raw_info = self.get_raw_user_info(token)
        return self._transform_user_info(raw_info)

    def _transform_user_info(self, raw_info: dict) -> OAuthUserInfo:
        raise NotImplementedError()


    def decode_state(self, encoded_state: str) -> Optional[Dict[str, Any]]:
        """
        Giải mã chuỗi state từ Base64 URL-safe thành dictionary JSON.
        """
        try:
            # Bổ sung ký tự đệm '=' nếu bị thiếu
            padding = len(encoded_state) % 4
            if padding != 0:
                encoded_state += '=' * (4 - padding)
                
            decoded_bytes = base64.urlsafe_b64decode(encoded_state.encode('utf-8'))
            decoded_json_string = decoded_bytes.decode('utf-8')
            state_data = json.loads(decoded_json_string)
            
            return state_data
        except Exception as e:
            logging.warning(f" {e}")
            return {}

class GitHubOAuth(OAuth):
    _AUTH_URL = 'https://github.com/login/oauth/authorize'
    _TOKEN_URL = 'https://github.com/login/oauth/access_token'
    _USER_INFO_URL = 'https://api.github.com/user'
    _EMAIL_INFO_URL = 'https://api.github.com/user/emails'

    def get_authorization_url(self, return_to:Optional[str]=None):
        params = {
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri,
            'scope': 'user:email',  # Request only basic user information
            'return_to': return_to
        }
        return f"{self._AUTH_URL}?{urllib.parse.urlencode(params)}"

    def get_access_token(self, code: str):
        data = {
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'code': code,
            'redirect_uri': self.redirect_uri
        }
        headers = {'Accept': 'application/json'}
        response = requests.post(self._TOKEN_URL, data=data, headers=headers)

        response_json = response.json()
        access_token = response_json.get('access_token')

        if not access_token:
            raise ValueError(f"Error in GitHub OAuth: {response_json}")

        return access_token

    def get_raw_user_info(self, token: str):
        headers = {'Authorization': f"token {token}"}
        response = requests.get(self._USER_INFO_URL, headers=headers)
        response.raise_for_status()
        user_info = response.json()

        email_response = requests.get(self._EMAIL_INFO_URL, headers=headers)
        email_info = email_response.json()
        primary_email = next((email for email in email_info if email['primary'] == True), None)

        return {**user_info, 'email': primary_email['email']}

    def _transform_user_info(self, raw_info: dict) -> OAuthUserInfo:
        email = raw_info.get('email')
        if not email:
            email = f"{raw_info['id']}+{raw_info['login']}@users.noreply.github.com"
        return OAuthUserInfo(
            id=str(raw_info['id']),
            name=raw_info['name'],
            email=email
        )


class GoogleOAuth(OAuth):
    _AUTH_URL = 'https://accounts.google.com/o/oauth2/v2/auth'
    _TOKEN_URL = 'https://oauth2.googleapis.com/token'
    _USER_INFO_URL = 'https://www.googleapis.com/oauth2/v3/userinfo'

    def _create_state(self, state_data: Dict={}) -> str:
        json_string = json.dumps(state_data)
        encoded_state = base64.urlsafe_b64encode(json_string.encode('utf-8')).decode('utf-8').rstrip('=')
        
        return encoded_state

    def get_authorization_url(self, return_to:Optional[str]=None):
        state = self._create_state({'return_to':return_to})
        params = {
            'client_id': self.client_id,
            'response_type': 'code',
            'redirect_uri': self.redirect_uri,
            'scope': 'openid email profile',
            'state': state
        }
        return f"{self._AUTH_URL}?{urllib.parse.urlencode(params)}"

    def get_access_token(self, code: str):
        data = {
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'code': code,
            'grant_type': 'authorization_code',
            'redirect_uri': self.redirect_uri
        }
        headers = {'Accept': 'application/json'}
        response = requests.post(self._TOKEN_URL, data=data, headers=headers)

        response_json = response.json()
        access_token = response_json.get('access_token')

        if not access_token:
            raise ValueError(f"Error in Google OAuth: {response_json}")

        return access_token

    def get_raw_user_info(self, token: str):
        headers = {'Authorization': f"Bearer {token}"}
        response = requests.get(self._USER_INFO_URL, headers=headers)
        response.raise_for_status()
        return response.json()

    def _transform_user_info(self, raw_info: dict) -> OAuthUserInfo:
        return OAuthUserInfo(
            id=str(raw_info['sub']),
            name=raw_info.get('name'),
            email=raw_info['email']
        )


class MicrosoftOAuth(OAuth):
    _AUTH_URL = 'https://login.microsoftonline.com/common/oauth2/v2.0/authorize'
    _TOKEN_URL = 'https://login.microsoftonline.com/common/oauth2/v2.0/token'
    _USER_INFO_URL = 'https://graph.microsoft.com/v1.0/me'

    def _create_state(self, state_data: Dict={}) -> str:
        json_string = json.dumps(state_data)
        encoded_state = base64.urlsafe_b64encode(json_string.encode('utf-8')).decode('utf-8').rstrip('=')
        
        return encoded_state

    def get_authorization_url(self, return_to:Optional[str]=None):
        state = self._create_state({'return_to':return_to})
        params = {
            'client_id': self.client_id,
            'response_type': 'code',
            'redirect_uri': self.redirect_uri,
            'scope': 'openid email profile User.Read',
            'state': state,
            'response_mode': 'query'
        }
        return f"{self._AUTH_URL}?{urllib.parse.urlencode(params)}"

    def get_access_token(self, code: str):
        data = {
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'code': code,
            'grant_type': 'authorization_code',
            'redirect_uri': self.redirect_uri
        }
        headers = {'Content-Type': 'application/x-www-form-urlencoded'}
        response = requests.post(self._TOKEN_URL, data=data, headers=headers)

        response_json = response.json()
        access_token = response_json.get('access_token')

        if not access_token:
            raise ValueError(f"Error in Microsoft OAuth: {response_json}")

        return access_token

    def get_raw_user_info(self, token: str):
        headers = {'Authorization': f"Bearer {token}"}
        response = requests.get(self._USER_INFO_URL, headers=headers)
        response.raise_for_status()
        return response.json()

    def _transform_user_info(self, raw_info: dict) -> OAuthUserInfo:
        # Microsoft Graph API returns 'id', 'displayName', and 'userPrincipalName' or 'mail'
        email = raw_info.get('mail') or raw_info.get('userPrincipalName')
        name = raw_info.get('displayName') or email.split('@')[0]
        
        return OAuthUserInfo(
            id=str(raw_info['id']),
            name=name,
            email=email
        )



