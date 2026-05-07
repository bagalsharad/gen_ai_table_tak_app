from __future__ import annotations
"""In-memory repository implementation for local development without DynamoDB."""

import logging
import copy
from typing import Any

logger = logging.getLogger(__name__)


class InMemoryRepository:
    """Drop-in replacement for DynamoDBRepository that stores data in memory.
    Used when DynamoDB Local is not available.
    """

    def __init__(self, table_name: str):
        self._table_name = table_name
        self._items: list[dict] = []
        logger.info(f"InMemoryRepository initialized for: {table_name}")

    async def put_item(self, item: dict) -> dict:
        # Upsert by PK+SK
        pk = item.get("PK")
        sk = item.get("SK")
        for i, existing in enumerate(self._items):
            if existing.get("PK") == pk and existing.get("SK") == sk:
                self._items[i] = copy.deepcopy(item)
                return item
        self._items.append(copy.deepcopy(item))
        return item

    async def get_item(self, key: dict) -> dict | None:
        pk = key.get("PK")
        sk = key.get("SK")
        for item in self._items:
            if item.get("PK") == pk and item.get("SK") == sk:
                return copy.deepcopy(item)
        return None

    async def update_item(
        self, key: dict, update_expression: str,
        expression_values: dict, expression_names: dict | None = None,
    ) -> dict:
        pk = key.get("PK")
        sk = key.get("SK")

        # Reverse map expression_names: #s -> status
        name_map = {}
        if expression_names:
            name_map = {v: v for k, v in expression_names.items()}
            # Also map placeholder to real name: #s -> status
            name_map.update(expression_names)

        for i, item in enumerate(self._items):
            if item.get("PK") == pk and item.get("SK") == sk:
                # Parse simple SET expressions: SET #s = :s, updated_at = :u
                set_part = update_expression.replace("SET ", "")
                assignments = [a.strip() for a in set_part.split(",")]
                for assignment in assignments:
                    parts = assignment.split("=")
                    if len(parts) == 2:
                        attr_name = parts[0].strip()
                        val_placeholder = parts[1].strip()
                        # Resolve expression name aliases
                        if attr_name in (expression_names or {}):
                            attr_name = expression_names[attr_name]
                        # Get value from expression_values
                        if val_placeholder in expression_values:
                            self._items[i][attr_name] = expression_values[val_placeholder]
                return copy.deepcopy(self._items[i])
        return {}

    async def query(
        self, key_condition: str, expression_values: dict,
        index_name: str | None = None, limit: int = 100,
        scan_forward: bool = True,
    ) -> list[dict]:
        results = []

        # Determine which key fields to match
        # Handle: "PK = :pk AND begins_with(SK, :sk)" or "GSI1PK = :pk"
        pk_field = "PK"
        sk_field = "SK"
        if index_name:
            pk_field = f"{index_name}PK"
            sk_field = f"{index_name}SK"

        pk_val = None
        sk_prefix = None

        # Extract PK value
        for placeholder, val in expression_values.items():
            if "pk" in placeholder.lower() or placeholder == ":pk":
                pk_val = val
            elif "sk" in placeholder.lower() or placeholder == ":sk":
                sk_prefix = val

        for item in self._items:
            if item.get(pk_field) == pk_val:
                if sk_prefix:
                    item_sk = item.get(sk_field, "")
                    if isinstance(item_sk, str) and item_sk.startswith(sk_prefix):
                        results.append(copy.deepcopy(item))
                else:
                    results.append(copy.deepcopy(item))

        # Sort by SK
        results.sort(key=lambda x: str(x.get(sk_field, "")), reverse=not scan_forward)
        return results[:limit]

    async def delete_item(self, key: dict) -> None:
        pk = key.get("PK")
        sk = key.get("SK")
        self._items = [
            item for item in self._items
            if not (item.get("PK") == pk and item.get("SK") == sk)
        ]

    async def scan_all(self, limit: int = 100) -> list[dict]:
        return [copy.deepcopy(item) for item in self._items[:limit]]
