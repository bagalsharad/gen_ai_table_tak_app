from __future__ import annotations
"""Menu API schemas."""

from pydantic import BaseModel


class ModifierOptionResponse(BaseModel):
    name: str
    price_adjustment: float = 0.0


class ModifierGroupResponse(BaseModel):
    name: str
    required: bool = False
    max_selections: int = 1
    options: list[ModifierOptionResponse] = []


class MenuItemResponse(BaseModel):
    item_id: str
    restaurant_id: str
    name: str
    description: str
    price: float
    category: str
    prep_time_minutes: int
    available: bool
    image_url: str
    allergens: list[str] = []
    modifier_groups: list[ModifierGroupResponse] = []
    tags: list[str] = []
    calories: int | None = None


class MenuResponse(BaseModel):
    items: list[MenuItemResponse]
    categories: list[str]
    count: int
