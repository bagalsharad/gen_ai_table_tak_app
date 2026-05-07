from __future__ import annotations
"""Menu service — business logic for menu operations."""

import logging
from app.models.menu import MenuItem
from app.repositories.menu_repo import MenuRepository
from app.schemas.menu_schemas import MenuItemResponse, MenuResponse, ModifierGroupResponse, ModifierOptionResponse

logger = logging.getLogger(__name__)


class MenuService:
    def __init__(self, menu_repo: MenuRepository):
        self._menu_repo = menu_repo

    async def get_menu(self, restaurant_id: str, category: str | None = None) -> MenuResponse:
        items = await self._menu_repo.get_menu(restaurant_id)
        if category:
            items = [i for i in items if i.category.lower() == category.lower()]

        categories = sorted(set(i.category for i in items))
        return MenuResponse(
            items=[self._to_response(i) for i in items],
            categories=categories,
            count=len(items),
        )

    async def get_item(self, restaurant_id: str, item_id: str) -> MenuItemResponse | None:
        item = await self._menu_repo.get_item(restaurant_id, item_id)
        return self._to_response(item) if item else None

    async def seed_menu(self, restaurant_id: str, items: list[MenuItem]) -> int:
        """Seed menu items — used for initial data loading."""
        for item in items:
            await self._menu_repo.create_item(item)
        logger.info(f"Seeded {len(items)} menu items for restaurant {restaurant_id}")
        return len(items)

    def _to_response(self, item: MenuItem) -> MenuItemResponse:
        return MenuItemResponse(
            item_id=item.item_id,
            restaurant_id=item.restaurant_id,
            name=item.name,
            description=item.description,
            price=item.price,
            category=item.category,
            prep_time_minutes=item.prep_time_minutes,
            available=item.available,
            image_url=item.image_url,
            allergens=item.allergens,
            tags=item.tags,
            calories=item.calories,
            modifier_groups=[
                ModifierGroupResponse(
                    name=mg.name,
                    required=mg.required,
                    max_selections=mg.max_selections,
                    options=[
                        ModifierOptionResponse(name=o.name, price_adjustment=o.price_adjustment)
                        for o in mg.options
                    ],
                )
                for mg in item.modifier_groups
            ],
        )
