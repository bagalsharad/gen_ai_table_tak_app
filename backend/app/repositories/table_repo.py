from __future__ import annotations
"""Table repository — DynamoDB persistence for tables and sessions."""

from app.models.table import Table, TableSession, TableStatus
from app.repositories.base import DynamoDBRepository
from app.utils.id_generator import utc_now


class TableRepository:
    """Table repository with pluggable storage backend."""

    def __init__(self, storage=None):
        self._store = storage if storage is not None else DynamoDBRepository("tables")

    def _table_to_dynamo(self, table: Table) -> dict:
        return {
            "PK": f"REST#{table.restaurant_id}",
            "SK": f"TABLE#{table.table_id}",
            "table_id": table.table_id,
            "restaurant_id": table.restaurant_id,
            "table_number": table.table_number,
            "capacity": table.capacity,
            "status": table.status.value,
            "session_id": table.session_id,
            "zone": table.zone,
        }

    def _table_from_dynamo(self, data: dict) -> Table:
        return Table(
            table_id=data["table_id"],
            restaurant_id=data["restaurant_id"],
            table_number=int(data["table_number"]),
            capacity=int(data["capacity"]),
            status=TableStatus(data["status"]),
            session_id=data.get("session_id"),
            zone=data.get("zone", "main"),
        )

    def _session_to_dynamo(self, session: TableSession) -> dict:
        return {
            "PK": f"SESSION#{session.session_id}",
            "SK": "META",
            "session_id": session.session_id,
            "restaurant_id": session.restaurant_id,
            "table_id": session.table_id,
            "customer_count": session.customer_count,
            "started_at": session.started_at,
            "ended_at": session.ended_at,
            "is_active": session.is_active,
        }

    async def get_tables(self, restaurant_id: str) -> list[Table]:
        items = await self._store.query(
            key_condition="PK = :pk AND begins_with(SK, :sk)",
            expression_values={":pk": f"REST#{restaurant_id}", ":sk": "TABLE#"},
        )
        return [self._table_from_dynamo(item) for item in items]

    async def get_table(self, restaurant_id: str, table_id: str) -> Table | None:
        data = await self._store.get_item(
            {"PK": f"REST#{restaurant_id}", "SK": f"TABLE#{table_id}"}
        )
        return self._table_from_dynamo(data) if data else None

    async def create_table(self, table: Table) -> Table:
        await self._store.put_item(self._table_to_dynamo(table))
        return table

    async def update_table_status(
        self, restaurant_id: str, table_id: str,
        status: TableStatus, session_id: str | None = None,
    ) -> dict:
        return await self._store.update_item(
            key={"PK": f"REST#{restaurant_id}", "SK": f"TABLE#{table_id}"},
            update_expression="SET #s = :s, session_id = :sid",
            expression_values={":s": status.value, ":sid": session_id},
            expression_names={"#s": "status"},
        )

    async def create_session(self, session: TableSession) -> TableSession:
        await self._store.put_item(self._session_to_dynamo(session))
        return session
