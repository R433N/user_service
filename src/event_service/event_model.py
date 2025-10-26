#this file contains the event model for the event service
from datetime import datetime as dateTime
from src.event_service.event_schema import eventCreate
from typing import Optional


class eventModel:
    def __init__(self, when: dateTime, source: str, type: str, payload: dict, user: Optional[str] = None):
        self.when = when
        self.source = source
        self.type = type
        self.payload = payload
        self.user = user

    def whatEvent(self, event: eventCreate) -> str:
        #Including what event has happened 
        if event.type == "text-highlight":
            content = event.payload.get("content", "")
            return f"{event.user} + highlighted text: + '{content}'"
        elif event.type == "link-out":
            url = event.payload.get("url", "")
            return f"{event.user} + clicked link: + '{url}'"
        else:
            return f"{event.user} + performed an unknown event type: + '{event.type}'"
    
