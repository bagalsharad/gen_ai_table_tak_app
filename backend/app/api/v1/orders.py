from __future__ import annotations
"""Order API endpoints."""

from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Query
from app.schemas.order_schemas import (
    CreateOrderRequest, UpdateOrderStatusRequest,
    OrderResponse, OrderListResponse,
)
from app.models.order import OrderStatus
from app.services.order_service import OrderService
from app.middleware.auth import UserClaims, get_current_user, require_role
from app.dependencies import get_order_service

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    request: CreateOrderRequest,
    user: Annotated[UserClaims, Depends(require_role("customer", "waiter", "admin"))],
    service: Annotated[OrderService, Depends(get_order_service)],
):
    """Create a new order for a table."""
    try:
        return await service.create_order(request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: str,
    user: Annotated[UserClaims, Depends(get_current_user)],
    service: Annotated[OrderService, Depends(get_order_service)],
):
    """Get order by ID."""
    order = await service.get_order(order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@router.put("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: str,
    request: UpdateOrderStatusRequest,
    user: Annotated[UserClaims, Depends(require_role("kitchen", "admin"))],
    service: Annotated[OrderService, Depends(get_order_service)],
):
    """Update order status (kitchen/admin only)."""
    result = await service.update_status(order_id, request.status)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return result


@router.get("", response_model=OrderListResponse)
async def list_orders(
    user: Annotated[UserClaims, Depends(get_current_user)],
    service: Annotated[OrderService, Depends(get_order_service)],
    table_id: str | None = Query(None),
    status_filter: OrderStatus | None = Query(None, alias="status"),
):
    """List orders by table or status."""
    if table_id:
        orders = await service.get_orders_by_table(table_id)
    elif status_filter:
        orders = await service.get_orders_by_status(status_filter)
    else:
        orders = []
    return OrderListResponse(orders=orders, count=len(orders))
