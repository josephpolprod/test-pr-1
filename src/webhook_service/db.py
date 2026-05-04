"""In-memory event store. Replace with real DB in production."""

from threading import Lock

from webhook_service.models import ProcessedEvent


class EventStore:
    def __init__(self) -> None:
        self._events: dict[str, ProcessedEvent] = {}
        self._lock = Lock()

    def exists(self, event_id: str) -> bool:
        with self._lock:
            return event_id in self._events

    def save(self, event: ProcessedEvent) -> None:
        with self._lock:
            self._events[event.event_id] = event

    def get(self, event_id: str) -> ProcessedEvent | None:
        with self._lock:
            return self._events.get(event_id)

    def count(self) -> int:
        with self._lock:
            return len(self._events)


_store = EventStore()


def get_store() -> EventStore:
    return _store
