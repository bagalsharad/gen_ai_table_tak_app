from __future__ import annotations
"""Event publisher — local in-memory bus for development, EventBridge for production."""

import logging
import asyncio
from typing import Callable, Any
from app.schemas.event_schemas import DomainEvent, EventType
from app.config import get_settings

logger = logging.getLogger(__name__)


class EventPublisher:
    """In-memory event publisher for local development.
    In production, this would publish to AWS EventBridge.
    """

    def __init__(self):
        self._handlers: dict[EventType, list[Callable]] = {}
        self._event_log: list[DomainEvent] = []

    def subscribe(self, event_type: EventType, handler: Callable) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
        logger.info(f"Subscribed handler to {event_type.value}")

    async def publish(self, event: DomainEvent) -> None:
        self._event_log.append(event)
        logger.info(
            f"Event published: {event.event_type.value} | "
            f"id={event.event_id} | correlation={event.correlation_id}"
        )

        handlers = self._handlers.get(event.event_type, [])
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(event)
                else:
                    handler(event)
            except Exception as e:
                logger.error(
                    f"Event handler failed: {event.event_type.value} | error={e}"
                )

    def get_event_log(self, limit: int = 100) -> list[DomainEvent]:
        return self._event_log[-limit:]


# Singleton for the application
_publisher: EventPublisher | None = None


def get_event_publisher() -> EventPublisher:
    global _publisher
    if _publisher is None:
        _publisher = EventPublisher()
    return _publisher
