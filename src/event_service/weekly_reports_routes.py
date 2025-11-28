from fastapi import APIRouter, Depends, Response
from src.user_service.models.user import(
    UserRepository,
    get_user_repository
)
from src.event_service.weekly_stats_repository import(
    WeeklyStatsRepository,
    get_weekly_stats_repository
)
import uuid

router = APIRouter(prefix = "/v2/users", tags=["weekly-reports"])

@router.get("/{user_id}/weekly-report")
async def get_weekly_report(
    user_id: str,
    response: Response,
    user_repo: UserRepository = Depends(get_user_repository),
    weekly_repo: WeeklyStatsRepository = Depends(get_weekly_stats_repository),
):

    try:
        user_uuid = uuid.UUID(user_id)
    except ValueError:
        response.status_code = 400
        return {"detail": "Invalid User ID format"}   

    # Verify user exists
    user = await user_repo.get_by_user_id(user_id)
    if not user:
        response.status_code = 400
        return {"detail": "User does not exists"}   

    # Get current week stats
    current_week = weekly_repo.get_or_create_currentweek(user_uuid)

    # Get previous week stats
    previous_week = weekly_repo.get_previous_week(user_uuid)

    # Calculate current leaderboard rank
    all_users = user_repo.get_leaderboard()
    current_rank = next((idx + 1 for idx, u in enumerate(all_users) if str(u.id) == user_id), len(all_users))

    weekly_repo.update_rank(user_uuid, current_rank)

    # Calculate completion rate for current week
    completion_rate = 0.0
    if current_week.total_sessions > 0:
        completion_rate = (current_week.completed_sessions / current_week.total_sessions) * 100

    # Calculate completion rate for previous week
    previous_completion_rate = 0.0
    if previous_week and previous_week.total_sessions > 0: 
        previous_completion_rate = (previous_week.completed_sessions / previous_week.total_sessions) * 100

    # Calculate comparisons
    previous_minutes = previous_week.total_minutes if previous_week else 0
    current_minutes = current_week.total_minutes
    minutes_difference = current_minutes - previous_minutes

    # Calculate percent change
    if previous_minutes > 0:
        percent_change = (minutes_difference / previous_minutes) * 100
    else:
        percent_change = 100.0 if current_minutes > 0 else 0.0

    # Rank comparison (lower rank number = better)
    previous_rank = previous_week.rank if previous_week else None
    rank_change = (
        previous_rank - current_rank
        if previous_rank is not None else None
    )
    rank_improved = (rank_change > 0) if rank_change is not None else False
    #rank_change = None
    #rank_improved = False
    #if previous_rank and current_rank:
    #    rank_change = previous_rank - current_rank
    #    rank_improved = rank_change > 0

    return {
        "user": {
            "id": user_id,
            "name": user.name,
            "email":user.email
        },
        "current_week": {
            "week_start": current_week.week_start.isoformat(),
            "week_end": current_week.week_end.isoformat(),
            "total_minutes": current_minutes,
            "total_hours": round(current_minutes / 60, 2),
            "rank": current_rank,
            "completed_sessions": current_week.completed_sessions,
            "total_sessions": current_week.total_sessions,
            "completion_rate": round(completion_rate, 1),
        },
        "previous_week": {
            "total_minutes": previous_minutes,
            "total_hours": round(previous_minutes / 60, 2),
            "rank": previous_rank,
            "completed_sessions": previous_week.completed_sessions if previous_week else 0,
            "total_sessions": previous_week.total_sessions if previous_week else 0,
            "completion_rate": round(previous_completion_rate, 1),
        },
        "comparison": {
            "minutes-difference": minutes_difference,
            "hours_difference": round(minutes_difference / 60, 2),
            "percent_change": round(percent_change, 1),
            "is_improving": minutes_difference > 0,
            "rank_change": rank_change,
            "rank_improved": rank_improved,
            "completion_rate_change": round(completion_rate - previous_completion_rate, 1),
        },
        "all_time": {
            "total_minutes": user.total_seconds,
            #"total_hours": round(user.total_minutes / 60, 2),
            "total_hours": round(user.total_seconds / 3600, 2)
        }
    }       

@router.get("/{user_id}/weekly-history")
#Get user's weekly stats history (last N weeks)
async def get_weekly_history(    
    user_id: str,
    response: Response,
    limit: int = 10,
    user_repo: UserRepository = Depends(get_user_repository),
    weekly_repo: WeeklyStatsRepository = Depends(get_weekly_stats_repository),
):
    # Validate and convert user_id to UUID
    try:
        user_uuid = uuid.UUID(user_id)
    except ValueError:
        response.status_code = 400
        return {"detail": "Invalid User ID format"}
    
    # Verify user exists
    user = await user_repo.get_by_user_id(user_id)
    if not user:
        response.status_code = 404
        return {"detail": "User not found"}

    history = weekly_repo.get_user_history(user_uuid, limit)

    return {
        "user_id": user_id,
        "weeks": [
            {
                "week_start": week.week_start.isoformat(),
                "week_end": week.week_end.isoformat(),
                "total_minutes": week.total_minutes,
                "total_hours": round(week.total_minutes / 60, 2),
                "rank": week.rank,
                "completed_sessions": week.completed_sessions,
                "total_sessions": week.total_sessions,
                "completion_rate": round(
                    (week.completed_sessions / week.total_sessions * 100), 1
                ) if week.total_sessions > 0 else 0,
            }
            for week in history
        ]
    }


