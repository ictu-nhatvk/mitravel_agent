from typing import Optional

from werkzeug.exceptions import HTTPException


class BaseHTTPException(HTTPException):
    error_code: str = 'unknown'
    data: Optional[dict] = None

    def __init__(self, description=None, response=None):
        super().__init__(description, response)

        self.data = {
            "code": self.error_code,
            "message": self.description,
            "status": self.code,
        }


class WorkspaceCurrentlyQuotaExceededError(BaseHTTPException):
    error_code = 'workspace_quota_exceeded'
    description = "Your workspace quota has been exhausted. " \
                  "Please contact the administrator to increase the limit."
    code = 400


class WorkspaceCurrentlyExpiredError(BaseHTTPException):
    error_code = 'workspace_quota_expired'
    description = "Your workspace quota has expired. " \
                  "Please contact the administrator to increase the limit."
    code = 400