from __future__ import annotations
"""JWT authentication middleware."""

import logging
from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from pydantic import BaseModel
from app.config import get_settings

logger = logging.getLogger(__name__)
security = HTTPBearer()


class UserClaims(BaseModel):
    """Decoded JWT claims."""
    sub: str  # user id
    role: str  # customer, waiter, kitchen, admin
    restaurant_id: str
    exp: int


ROLE_HIERARCHY = {
    "admin": ["admin", "kitchen", "waiter", "customer"],
    "kitchen": ["kitchen"],
    "waiter": ["waiter", "customer"],
    "customer": ["customer"],
}


def create_token(user_id: str, role: str, restaurant_id: str) -> str:
    """Create a JWT token."""
    settings = get_settings()
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expiration_minutes)
    payload = {
        "sub": user_id,
        "role": role,
        "restaurant_id": restaurant_id,
        "exp": int(expires.timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> UserClaims:
    """Decode and validate a JWT token."""
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        return UserClaims(**payload)
    except JWTError as e:
        logger.warning(f"JWT decode failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> UserClaims:
    """FastAPI dependency to extract current user from JWT."""
    return decode_token(credentials.credentials)


def require_role(*allowed_roles: str):
    """FastAPI dependency factory for role-based access control."""
    async def check_role(user: Annotated[UserClaims, Depends(get_current_user)]) -> UserClaims:
        user_roles = ROLE_HIERARCHY.get(user.role, [])
        if not any(r in user_roles for r in allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role: {', '.join(allowed_roles)}",
            )
        return user
    return check_role
