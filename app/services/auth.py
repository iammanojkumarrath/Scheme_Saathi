from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from dataclasses import dataclass

from app.services.supabase import auth_client

bearer = HTTPBearer(auto_error=False)


@dataclass
class Principal:
    id: str
    email: str | None
    access_token: str


async def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credentials is None:
        raise HTTPException(status_code=401, detail={"code": "AUTH_REQUIRED", "message": "Bearer access token required"})
    try:
        response = auth_client().auth.get_user(credentials.credentials)
        user = getattr(response, "user", None) or response.get("user")
        if not user:
            raise ValueError("No user in token result")
        return Principal(id=str(user.id), email=getattr(user, "email", None), access_token=credentials.credentials)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail={"code": "AUTH_UNAVAILABLE", "message": str(exc)}) from exc
    except Exception as exc:
        raise HTTPException(status_code=401, detail={"code": "INVALID_TOKEN", "message": "Access token is invalid or expired"}) from exc


async def optional_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credentials is None:
        return None
    return await current_user(credentials)
