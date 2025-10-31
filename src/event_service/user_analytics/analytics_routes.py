#this file will help setup the routes for the user analytics service
from fastapi import APIRouter, HTTPException, Query
from src.event_service.user_analytics.analytics_repository import AnalyticsRepository

router = APIRouter(prefix="/v2/analytics", tags=["analytics"])

@router.get("")
async def get_analytics(on: str = Query(default = None), since: str = Query(default = None)):
    repo = AnalyticsRepository()
    if on :
        #return stats for that specific day
        try:
            analytics = await repo.get_analytics_by_date(on)
            return analytics
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    if since: 
        #return stats since that date to today
        try:
            analytics = await repo.get_analytics_since_date(since)
            return analytics
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
        
    #default to today's stats
    try: 
        analytics = await repo.get_todays_stats()
        return analytics
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))