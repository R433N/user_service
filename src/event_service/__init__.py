from typing import List
from src.event_service.event_schema import eventCreate


class EventRepository:
    """Minimal in-memory repository for tests.

    Methods are async to match the usage in routes.
    """
    def __init__(self):
        # store events in a list
        self._events: List[eventCreate] = []

    async def create_event(self, event: eventCreate) -> eventCreate:
        self._events.append(event)
        return {"message": "Event created successfully"}

    async def get_events(self, type: str = None, source: str = None, before: str = None, after: str = None, user: str = None):
        # very simple filtering for tests
        results = self._events
        if type:
            results = [e for e in results if e.type == type]
        return results


__all__ = ["EventRepository"]
