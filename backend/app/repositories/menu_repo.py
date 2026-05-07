from __future__ import annotations
"""Menu repository — DynamoDB persistence for menu items."""

from decimal import Decimal
from app.models.menu import MenuItem, MenuItemModifierGroup, MenuItemModifierOption
from app.repositories.base import DynamoDBRepository


class MenuRepository:
    """Menu repository with pluggable storage backend."""

    def __init__(self, storage=None):
        self._store = storage if storage is not None else DynamoDBRepository("menu")

    def _to_dynamo(self, item: MenuItem) -> dict:
        return {
            "PK": f"REST#{item.restaurant_id}",
            "SK": f"ITEM#{item.item_id}",
            "GSI1PK": f"CAT#{item.category}",
            "GSI1SK": item.name,
            "item_id": item.item_id,
            "restaurant_id": item.restaurant_id,
            "name": item.name,
            "description": item.description,
            "price": Decimal(str(item.price)),
            "category": item.category,
            "prep_time_minutes": item.prep_time_minutes,
            "available": item.available,
            "image_url": item.image_url,
            "allergens": item.allergens,
            "tags": item.tags,
            "calories": item.calories,
            "modifier_groups": [
                {
                    "name": mg.name,
                    "required": mg.required,
                    "max_selections": mg.max_selections,
                    "options": [
                        {"name": o.name, "price_adjustment": Decimal(str(o.price_adjustment))}
                        for o in mg.options
                    ],
                }
                for mg in item.modifier_groups
            ],
        }

    def _from_dynamo(self, data: dict) -> MenuItem:
        modifier_groups = []
        for mg_data in data.get("modifier_groups", []):
            options = [
                MenuItemModifierOption(
                    name=o["name"],
                    price_adjustment=float(o.get("price_adjustment", 0)),
                )
                for o in mg_data.get("options", [])
            ]
            modifier_groups.append(MenuItemModifierGroup(
                name=mg_data["name"],
                required=mg_data.get("required", False),
                max_selections=int(mg_data.get("max_selections", 1)),
                options=options,
            ))
        return MenuItem(
            item_id=data["item_id"],
            restaurant_id=data["restaurant_id"],
            name=data["name"],
            description=data.get("description", ""),
            price=float(data["price"]),
            category=data["category"],
            prep_time_minutes=int(data.get("prep_time_minutes", 10)),
            available=data.get("available", True),
            image_url=data.get("image_url", ""),
            allergens=data.get("allergens", []),
            modifier_groups=modifier_groups,
            tags=data.get("tags", []),
            calories=int(data["calories"]) if data.get("calories") else None,
        )

    async def get_menu(self, restaurant_id: str) -> list[MenuItem]:
        items = await self._store.query(
            key_condition="PK = :pk AND begins_with(SK, :sk)",
            expression_values={":pk": f"REST#{restaurant_id}", ":sk": "ITEM#"},
        )
        return [self._from_dynamo(item) for item in items]

    async def get_item(self, restaurant_id: str, item_id: str) -> MenuItem | None:
        data = await self.get_item_by_key(restaurant_id, item_id)
        return self._from_dynamo(data) if data else None

    async def get_item_by_key(self, restaurant_id: str, item_id: str) -> dict | None:
        return await self._store.get_item(
            {"PK": f"REST#{restaurant_id}", "SK": f"ITEM#{item_id}"}
        )

    async def create_item(self, item: MenuItem) -> MenuItem:
        await self._store.put_item(self._to_dynamo(item))
        return item

    async def get_by_category(self, category: str) -> list[MenuItem]:
        items = await self._store.query(
            key_condition="GSI1PK = :pk",
            expression_values={":pk": f"CAT#{category}"},
            index_name="GSI1",
        )
        return [self._from_dynamo(item) for item in items]
