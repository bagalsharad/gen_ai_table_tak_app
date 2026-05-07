from __future__ import annotations
"""Kitchen repository — DynamoDB persistence for kitchen queue."""

from decimal import Decimal
from app.models.kitchen import KitchenQueueItem, KitchenItemStatus
from app.repositories.base import DynamoDBRepository
from app.utils.id_generator import utc_now


class KitchenRepository:
    """Kitchen repository with pluggable storage backend."""

    def __init__(self, storage=None):
        self._store = storage if storage is not None else DynamoDBRepository("kitchen")

    def _to_dynamo(self, item: KitchenQueueItem) -> dict:
        return {
            "PK": f"KITCHEN#{item.restaurant_id}",
            "SK": f"QUEUE#{str(item.priority).zfill(3)}#{item.order_id}#{item.order_item_index}",
            "GSI1PK": f"ORDER#{item.order_id}",
            "GSI1SK": f"ITEM#{item.order_item_index}",
            "restaurant_id": item.restaurant_id,
            "order_id": item.order_id,
            "order_item_index": item.order_item_index,
            "item_name": item.item_name,
            "quantity": item.quantity,
            "priority": item.priority,
            "estimated_prep_time": item.estimated_prep_time,
            "assigned_station": item.assigned_station,
            "status": item.status.value,
            "queued_at": item.queued_at,
            "started_at": item.started_at,
            "completed_at": item.completed_at,
            "special_instructions": item.special_instructions,
        }

    def _from_dynamo(self, data: dict) -> KitchenQueueItem:
        return KitchenQueueItem(
            restaurant_id=data["restaurant_id"],
            order_id=data["order_id"],
            order_item_index=int(data["order_item_index"]),
            item_name=data["item_name"],
            quantity=int(data["quantity"]),
            priority=int(data.get("priority", 0)),
            estimated_prep_time=int(data.get("estimated_prep_time", 10)),
            assigned_station=data.get("assigned_station", "general"),
            status=KitchenItemStatus(data["status"]),
            queued_at=data.get("queued_at", ""),
            started_at=data.get("started_at"),
            completed_at=data.get("completed_at"),
            special_instructions=data.get("special_instructions", ""),
        )

    async def add_to_queue(self, item: KitchenQueueItem) -> KitchenQueueItem:
        await self._store.put_item(self._to_dynamo(item))
        return item

    async def get_queue(self, restaurant_id: str, limit: int = 50) -> list[KitchenQueueItem]:
        items = await self._store.query(
            key_condition="PK = :pk AND begins_with(SK, :sk)",
            expression_values={":pk": f"KITCHEN#{restaurant_id}", ":sk": "QUEUE#"},
            limit=limit,
        )
        return [self._from_dynamo(item) for item in items]

    async def get_order_items(self, order_id: str) -> list[KitchenQueueItem]:
        items = await self._store.query(
            key_condition="GSI1PK = :pk",
            expression_values={":pk": f"ORDER#{order_id}"},
            index_name="GSI1",
        )
        return [self._from_dynamo(item) for item in items]
