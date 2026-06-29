"""
Event publisher interface for the AI Client Intelligence Platform.

Stage 1 (SPEP): In-process event dispatcher using Python asyncio.
Stage 2+: Replace with Redis Streams or Kafka without changing publishers.

The publisher interface is stable — changing the underlying transport
requires an ADR but does not break event-publishing code.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Callable, Awaitable

from shared.events.models import EventMetadata

logger = logging.getLogger(__name__)

# Handler type: an async function that receives an EventMetadata
EventHandler = Callable[[EventMetadata], Awaitable[None]]


class EventPublisher(ABC):
    """
    Abstract event publisher interface.

    All concrete publishers (in-process, Redis Streams, Kafka) implement this.
    Code that publishes events depends only on this interface.
    """

    @abstractmethod
    async def publish(self, event: EventMetadata) -> None:
        """
        Publish a domain event.

        Args:
            event: The canonical EventMetadata envelope to publish.

        Raises:
            PlatformError: If the event cannot be published.
        """
        ...

    @abstractmethod
    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        """
        Subscribe a handler to an event type.

        Args:
            event_type: Canonical event type string (e.g., "discovery.business.discovered")
            handler: Async callable to invoke when the event is published.
        """
        ...
