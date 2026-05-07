from __future__ import annotations
"""Kitchen service — business logic for kitchen queue operations."""

import logging
from app.models.kitchen import KitchenQueueItem, KitchenItemStatus
from app.repositories.kitchen_repo import KitchenRepository

logger = logging.getLogger(__name__)


class KitchenService:
    def __init__(self, kitchen_repo: KitchenRepository):
        self._kitchen_repo = kitchen_repo

    async def get_queue(self, restaurant_id: str) -> list[dict]:
        items = await self._kitchen_repo.get_queue(restaurant_id)
        return [self._to_dict(item) for item in items]

    async def get_order_items(self, order_id: str) -> list[dict]:
        items = await self._kitchen_repo.get_order_items(order_id)
        return [self._to_dict(item) for item in items]

    async def get_kitchen_load(self, restaurant_id: str) -> dict:
        """Get kitchen load metrics."""
        items = await self._kitchen_repo.get_queue(restaurant_id)
        queued = [i for i in items if i.status == KitchenItemStatus.QUEUED]
        in_progress = [i for i in items if i.status == KitchenItemStatus.IN_PROGRESS]
        total_prep_time = sum(i.estimated_prep_time for i in queued + in_progress)

        return {
            "restaurant_id": restaurant_id,
            "total_items": len(items),
            "queued": len(queued),
            "in_progress": len(in_progress),
            "estimated_total_prep_time_minutes": total_prep_time,
            "load_level": (
                "HIGH" if len(queued) > 20
                else "MEDIUM" if len(queued) > 10
                else "LOW"
            ),
        }

    def _to_dict(self, item: KitchenQueueItem) -> dict:
        return {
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
