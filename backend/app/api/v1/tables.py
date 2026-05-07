from __future__ import annotations
"""Table management API endpoints."""

from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from app.schemas.table_schemas import (
    StartSessionRequest, TableResponse,
    TableSessionResponse, TableListResponse,
)
from app.services.table_service import TableService
from app.middleware.auth import UserClaims, require_role
from app.dependencies import get_table_service

router = APIRouter(prefix="/tables", tags=["Tables"])


@router.get("", response_model=TableListResponse)
async def list_tables(
    user: Annotated[UserClaims, Depends(require_role("waiter", "admin"))],
    service: Annotated[TableService, Depends(get_table_service)],
    restaurant_id: str = Query(default="REST-001"),
):
    """List all tables for a restaurant."""
    return await service.get_tables(restaurant_id)


@router.get("/{table_id}", response_model=TableResponse)
async def get_table(
    table_id: str,
    user: Annotated[UserClaims, Depends(require_role("waiter", "admin"))],
    service: Annotated[TableService, Depends(get_table_service)],
    restaurant_id: str = Query(default="REST-001"),
):
    """Get table details."""
    table = await service.get_table(restaurant_id, table_id)
    if not table:
        raise HTTPException(status_code=404, detail="Table not found")
    return table


@router.post("/{table_id}/session", response_model=TableSessionResponse)
async def start_session(
    table_id: str,
    request: StartSessionRequest,
    user: Annotated[UserClaims, Depends(require_role("waiter", "admin"))],
    service: Annotated[TableService, Depends(get_table_service)],
    restaurant_id: str = Query(default="REST-001"),
):
    """Start a new table session."""
    try:
        return await service.start_session(restaurant_id, table_id, request.customer_count)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
