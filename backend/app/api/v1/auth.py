from __future__ import annotations
"""Auth API endpoints — login and token generation."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.middleware.auth import create_token

router = APIRouter(prefix="/auth", tags=["Auth"])


class LoginRequest(BaseModel):
    username: str
    password: str
    role: str = "customer"
    restaurant_id: str = "REST-001"


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    restaurant_id: str


# Demo users for development — replaced by Cognito in production
DEMO_USERS = {
    "customer1": {"password": "demo123", "role": "customer", "restaurant_id": "REST-001"},
    "waiter1": {"password": "demo123", "role": "waiter", "restaurant_id": "REST-001"},
    "kitchen1": {"password": "demo123", "role": "kitchen", "restaurant_id": "REST-001"},
    "admin1": {"password": "demo123", "role": "admin", "restaurant_id": "REST-001"},
}


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Authenticate user and return JWT token."""
    user = DEMO_USERS.get(request.username)
    if not user or user["password"] != request.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_token(
        user_id=request.username,
        role=user["role"],
        restaurant_id=user["restaurant_id"],
    )
    return LoginResponse(
        access_token=token,
        role=user["role"],
        restaurant_id=user["restaurant_id"],
    )
