#this file will set the routes for the event service 
#the routes will create the events and also apply the JSON (POST, GET) for the db
from fastapi import FastAPI
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from src.event_service.event_schema import eventCreate
from src.event_service import EventRepository


app = FastAPI()
router = APIRouter()


@router.post("/v2/events/", tags=["events"])
async def create_event(event: eventCreate, event_repo: EventRepository = Depends(EventRepository)):
    try:
        result = await event_repo.create_event(event)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/v2/events/", tags=["events"])
async def get_events(type: Optional[str] = None, source: Optional[str] = None, before: Optional[str] = None, after: Optional[str] = None, user: Optional[str] = None, event_repo: EventRepository = Depends(EventRepository)):
    try:
        events = await event_repo.get_events(type, source, before, after, user)
        return events
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


app.include_router(router)



