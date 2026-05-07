from __future__ import annotations
"""Dependency injection container for FastAPI.

Detects whether DynamoDB Local is available and falls back to
in-memory repositories when it isn't.
"""

import logging
from functools import lru_cache
from app.config import get_settings
from app.repositories.in_memory import InMemoryRepository
from app.repositories.order_repo import OrderRepository
from app.repositories.menu_repo import MenuRepository
from app.repositories.table_repo import TableRepository
from app.repositories.kitchen_repo import KitchenRepository
from app.services.order_service import OrderService
from app.services.menu_service import MenuService
from app.services.table_service import TableService
from app.services.kitchen_service import KitchenService
from app.events.publisher import get_event_publisher

logger = logging.getLogger(__name__)


@lru_cache
def _use_inmemory() -> bool:
    """Check if DynamoDB is reachable. If not, fall back to in-memory."""
    settings = get_settings()
    if not settings.dynamodb_endpoint:
        return False  # Use real AWS DynamoDB
    try:
        import boto3
        from botocore.config import Config
        client = boto3.client(
            "dynamodb",
            region_name=settings.aws_region,
            endpoint_url=settings.dynamodb_endpoint,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            config=Config(connect_timeout=2, read_timeout=2, retries={"max_attempts": 0}),
        )
        client.list_tables(Limit=1)
        logger.info("DynamoDB Local is reachable — using DynamoDB repositories")
        return False
    except Exception:
        logger.warning("DynamoDB Local not reachable — using in-memory repositories")
        return True


# Shared in-memory stores (so repos can share data across service boundaries)
_inmemory_stores: dict[str, InMemoryRepository] = {}


def _get_inmemory_store(table_name: str) -> InMemoryRepository:
    if table_name not in _inmemory_stores:
        _inmemory_stores[table_name] = InMemoryRepository(table_name)
    return _inmemory_stores[table_name]


@lru_cache
def get_order_repo() -> OrderRepository:
    if _use_inmemory():
        return OrderRepository(storage=_get_inmemory_store("orders"))
    return OrderRepository()


@lru_cache
def get_menu_repo() -> MenuRepository:
    if _use_inmemory():
        return MenuRepository(storage=_get_inmemory_store("menu"))
    return MenuRepository()


@lru_cache
def get_table_repo() -> TableRepository:
    if _use_inmemory():
        return TableRepository(storage=_get_inmemory_store("tables"))
    return TableRepository()


@lru_cache
def get_kitchen_repo() -> KitchenRepository:
    if _use_inmemory():
        return KitchenRepository(storage=_get_inmemory_store("kitchen"))
    return KitchenRepository()


def get_order_service() -> OrderService:
    return OrderService(
        order_repo=get_order_repo(),
        menu_repo=get_menu_repo(),
        kitchen_repo=get_kitchen_repo(),
        event_publisher=get_event_publisher(),
    )


def get_menu_service() -> MenuService:
    return MenuService(menu_repo=get_menu_repo())


def get_table_service() -> TableService:
    return TableService(
        table_repo=get_table_repo(),
        event_publisher=get_event_publisher(),
    )


def get_kitchen_service() -> KitchenService:
    return KitchenService(kitchen_repo=get_kitchen_repo())
