from __future__ import annotations
"""Table service — business logic for table and session management."""

import logging
from app.models.table import Table, TableSession, TableStatus
from app.repositories.table_repo import TableRepository
from app.schemas.table_schemas import TableResponse, TableSessionResponse, TableListResponse
from app.schemas.event_schemas import DomainEvent, EventType
from app.events.publisher import EventPublisher
from app.utils.id_generator import generate_session_id

logger = logging.getLogger(__name__)


class TableService:
    def __init__(self, table_repo: TableRepository, event_publisher: EventPublisher):
        self._table_repo = table_repo
        self._events = event_publisher

    async def get_tables(self, restaurant_id: str) -> TableListResponse:
        tables = await self._table_repo.get_tables(restaurant_id)
        return TableListResponse(
            tables=[self._to_response(t) for t in tables],
            count=len(tables),
        )

    async def get_table(self, restaurant_id: str, table_id: str) -> TableResponse | None:
        table = await self._table_repo.get_table(restaurant_id, table_id)
        return self._to_response(table) if table else None

    async def start_session(
        self, restaurant_id: str, table_id: str, customer_count: int = 1
    ) -> TableSessionResponse:
        table = await self._table_repo.get_table(restaurant_id, table_id)
        if not table:
            raise ValueError(f"Table not found: {table_id}")
        if table.status == TableStatus.OCCUPIED:
            raise ValueError(f"Table {table_id} is already occupied")

        session_id = generate_session_id()
        session = TableSession(
            session_id=session_id,
            restaurant_id=restaurant_id,
            table_id=table_id,
            customer_count=customer_count,
        )
        await self._table_repo.create_session(session)
        await self._table_repo.update_table_status(
            restaurant_id, table_id, TableStatus.OCCUPIED, session_id
        )

        await self._events.publish(DomainEvent(
            event_type=EventType.TABLE_SESSION_STARTED,
            restaurant_id=restaurant_id,
            payload={
                "table_id": table_id,
                "session_id": session_id,
                "customer_count": customer_count,
            },
        ))

        logger.info(f"Session started: {session_id} | table={table_id}")
        return TableSessionResponse(
            session_id=session.session_id,
            restaurant_id=session.restaurant_id,
            table_id=session.table_id,
            customer_count=session.customer_count,
            started_at=session.started_at,
            ended_at=session.ended_at,
            is_active=session.is_active,
        )

    async def seed_tables(self, restaurant_id: str, tables: list[Table]) -> int:
        for table in tables:
            await self._table_repo.create_table(table)
        logger.info(f"Seeded {len(tables)} tables for restaurant {restaurant_id}")
        return len(tables)

    def _to_response(self, table: Table) -> TableResponse:
        return TableResponse(
            table_id=table.table_id,
            restaurant_id=table.restaurant_id,
            table_number=table.table_number,
            capacity=table.capacity,
            status=table.status,
            session_id=table.session_id,
            zone=table.zone,
        )
