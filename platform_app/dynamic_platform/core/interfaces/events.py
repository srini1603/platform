# core/interfaces/events.py

from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List


EventPayload = Dict[str, Any]
EventHandler = Callable[[EventPayload], None]


class EventBus(ABC):
    """
    Platform-wide event bus interface.
    Core publishes events.
    Engines subscribe to events.
    """

    @abstractmethod
    def publish(self, event_name: str, payload: EventPayload) -> None:
        """
        Publish an event with the given payload.
        """
        pass

    @abstractmethod
    def subscribe(self, event_name: str, handler: EventHandler) -> None:
        """
        Subscribe a handler to an event.
        """
        pass
