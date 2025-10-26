from typing import List, Optional
from src.event_service.event_schema import eventCreate
from src.event_service.event_model import eventModel

_events: List[eventCreate] = []
class EventRepository:

    

    async def create_event(self, event: eventCreate) -> dict:
        #Store the event and run model logic to produce a summary.
        model = eventModel(event.when, event.source, event.type, event.payload, event.user)
        summary = model.whatEvent(event)
        _events.append(event)
        return {"message": "Event created successfully", "summary": summary}

    async def get_events(
        self,
        type: Optional[str] = None,
        source: Optional[str] = None,
        before: Optional[str] = None,
        after: Optional[str] = None,
        user: Optional[str] = None,
    ) -> List[eventCreate]:
        # very simple filtering for tests
        results = _events
        if type:
            results = [e for e in results if e.type == type]
        if source:
            results = [e for e in results if e.source == source]
        if user:
            results = [e for e in results if e.user == user]
        if before:
            results = [e for e in results if e.when < before]
        if after:
            results = [e for e in results if e.when > after]
        return results


__all__ = ["EventRepository"]
