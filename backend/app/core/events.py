"""
In-process event dispatcher for the AI Client Intelligence Platform — Stage 1.

Implements the EventPublisher interface using Python asyncio.
No external infrastructure required. Events are dispatched within the same process.

Stage 2 upgrade path: replace this with a RedisStreamsPublisher that implements
the same EventPublisher interface. Zero changes to event-publishing code.

IGF §9 Event Governance:
- Events use canonical type names from EventTypes
- All events carry the EventMetadata envelope
- Handlers are registered at startup, not per-request
- Handler failures are logged but do not fail the publisher
"""
from __future__ import annotations

import asyncio
import logging
from collections import defaultdict

import structlog

from shared.events.models import EventMetadata
from shared.events.publisher import EventHandler, EventPublisher

logger = structlog.get_logger(__name__)


class InProcessEventDispatcher(EventPublisher):
    """
    In-process async event dispatcher.

    Publishes events by calling all registered handlers asynchronously.
    Handlers run as asyncio tasks (fire-and-forget by default).

    Handler failures are caught and logged — a failing handler never
    propagates back to the publisher.
    """

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)
        self._wildcard_handlers: list[EventHandler] = []

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        """
        Register a handler for an event type.

        Use "*" as event_type to subscribe to all events.

        Args:
            event_type: Canonical event type (e.g., "discovery.business.discovered")
                        or "*" for wildcard subscription
            handler: Async callable that receives EventMetadata
        """
        if event_type == "*":
            self._wildcard_handlers.append(handler)
            logger.debug("Wildcard event handler registered", handler=handler.__qualname__)
        else:
            self._handlers[event_type].append(handler)
            logger.debug(
                "Event handler registered",
                event_type=event_type,
                handler=handler.__qualname__,
            )

    async def publish(self, event: EventMetadata) -> None:
        """
        Publish an event to all registered handlers.

        Dispatches to:
        1. Handlers registered for the specific event type
        2. Wildcard handlers ("*")

        Each handler runs as an independent asyncio task.
        Handler failures are caught and logged — they never propagate.

        Args:
            event: The canonical EventMetadata envelope
        """
        handlers = [
            *self._handlers.get(event.event_type, []),
            *self._wildcard_handlers,
        ]

        if not handlers:
            logger.debug(
                "No handlers for event type",
                event_type=event.event_type,
                event_id=str(event.event_id),
            )
            return

        logger.info(
            "Publishing event",
            event_type=event.event_type,
            event_id=str(event.event_id),
            handler_count=len(handlers),
        )

        # Dispatch all handlers concurrently
        tasks = [
            asyncio.create_task(
                self._safe_dispatch(handler, event),
                name=f"event-handler-{event.event_type}-{handler.__qualname__}",
            )
            for handler in handlers
        ]

        # Fire-and-forget: do not await tasks here.
        # They run in the background after the publisher returns.
        # If you need to await all handlers (e.g., for tests), use publish_and_wait().

    async def publish_and_wait(self, event: EventMetadata) -> None:
        """
        Publish an event and wait for all handlers to complete.

        Use this in tests to ensure all handlers have run before making assertions.
        In production code, prefer publish() (fire-and-forget).
        """
        handlers = [
            *self._handlers.get(event.event_type, []),
            *self._wildcard_handlers,
        ]

        if not handlers:
            return

        await asyncio.gather(
            *[self._safe_dispatch(handler, event) for handler in handlers],
            return_exceptions=True,
        )

    async def _safe_dispatch(
        self, handler: EventHandler, event: EventMetadata
    ) -> None:
        """
        Call a single handler, catching and logging any exception.

        A handler exception must never propagate back to the event publisher.
        This ensures one failing subscriber does not break others.
        """
        try:
            await handler(event)
        except Exception:
            logger.exception(
                "Event handler raised an exception",
                event_type=event.event_type,
                event_id=str(event.event_id),
                handler=handler.__qualname__,
            )

    @property
    def registered_event_types(self) -> list[str]:
        """Return list of event types with registered handlers."""
        return list(self._handlers.keys())

    @property
    def total_handler_count(self) -> int:
        """Return total number of registered handlers."""
        return sum(len(h) for h in self._handlers.values()) + len(self._wildcard_handlers)
