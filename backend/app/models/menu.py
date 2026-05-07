from __future__ import annotations
"""Menu domain models."""

from dataclasses import dataclass, field


@dataclass
class MenuItemModifierOption:
    name: str
    price_adjustment: float = 0.0


@dataclass
class MenuItemModifierGroup:
    name: str
    required: bool = False
    max_selections: int = 1
    options: list[MenuItemModifierOption] = field(default_factory=list)


@dataclass
class MenuItem:
    restaurant_id: str
    item_id: str
    name: str
    description: str
    price: float
    category: str
    prep_time_minutes: int = 10
    available: bool = True
    image_url: str = ""
    allergens: list[str] = field(default_factory=list)
    modifier_groups: list[MenuItemModifierGroup] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    calories: int | None = None
