from time import time
from src.event_service.user_analytics.analytics_config import AUTH_TTL_SECONDS, redis as r
ACTIVE_USERS = "active_users"

def record_event_start(user_id: str) -> None:
    now = int(time())
    r.client.setex(f"session_start:{user_id}", AUTH_TTL_SECONDS, now)
    r.client.sadd(ACTIVE_USERS, user_id)

def user_still_active(user_id: str) -> bool:
    if(r.client.sismember(ACTIVE_USERS, user_id)):
        return True

def remove_inactive(user_id: str) -> None:
    for user in r.client.smember(ACTIVE_USERS):
        if not r.client.exists(f"session_start:{user}"):
            r.client.srem(ACTIVE_USERS, user)
    
def get_active_users() -> list:
    return r.client.smembers(ACTIVE_USERS)

def get_active_users_count() -> int:
    remove_inactive(None)
    return r.client.scard(ACTIVE_USERS)
