from __future__ import annotations
"""Menu API endpoints."""

from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from app.schemas.menu_schemas import MenuResponse, MenuItemResponse
from app.services.menu_service import MenuService
from app.dependencies import get_menu_service

router = APIRouter(prefix="/menu", tags=["Menu"])


@router.get("", response_model=MenuResponse)
async def get_menu(
    service: Annotated[MenuService, Depends(get_menu_service)],
    restaurant_id: str = Query(default="REST-001"),
    category: str | None = Query(None),
):
    """Get restaurant menu. Public endpoint."""
    return await service.get_menu(restaurant_id, category)


@router.get("/{item_id}", response_model=MenuItemResponse)
async def get_menu_item(
    item_id: str,
    service: Annotated[MenuService, Depends(get_menu_service)],
    restaurant_id: str = Query(default="REST-001"),
):
    """Get a specific menu item."""
    item = await service.get_item(restaurant_id, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")
    return item
