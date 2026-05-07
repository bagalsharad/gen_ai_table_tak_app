from __future__ import annotations
"""Kitchen API endpoints."""

from typing import Annotated
from fastapi import APIRouter, Depends, Query
from app.services.kitchen_service import KitchenService
from app.middleware.auth import UserClaims, require_role
from app.dependencies import get_kitchen_service

router = APIRouter(prefix="/kitchen", tags=["Kitchen"])


@router.get("/queue")
async def get_kitchen_queue(
    user: Annotated[UserClaims, Depends(require_role("kitchen", "admin"))],
    service: Annotated[KitchenService, Depends(get_kitchen_service)],
    restaurant_id: str = Query(default="REST-001"),
):
    """Get the kitchen queue ordered by priority."""
    return await service.get_queue(restaurant_id)


@router.get("/load")
async def get_kitchen_load(
    user: Annotated[UserClaims, Depends(require_role("kitchen", "admin"))],
    service: Annotated[KitchenService, Depends(get_kitchen_service)],
    restaurant_id: str = Query(default="REST-001"),
):
    """Get kitchen load metrics."""
    return await service.get_kitchen_load(restaurant_id)


@router.get("/orders/{order_id}/items")
async def get_order_kitchen_items(
    order_id: str,
    user: Annotated[UserClaims, Depends(require_role("kitchen", "admin"))],
    service: Annotated[KitchenService, Depends(get_kitchen_service)],
):
    """Get kitchen items for a specific order."""
    return await service.get_order_items(order_id)
