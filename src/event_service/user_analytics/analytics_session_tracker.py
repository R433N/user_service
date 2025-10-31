from time import time
from src.event_service.user_analytics.analytics_config import AUTH_TTL_SECONDS, get_redis_client
ACTIVE_USERS = "active_users"



def record_event_start(user_id: str) -> None:
    r = get_redis_client()
    if not r:
        # Redis not available; skip recording (safe no-op)
        return
    now = int(time())
    r.setex(f"session_start:{user_id}", AUTH_TTL_SECONDS, now)
    r.sadd(ACTIVE_USERS, user_id)

def user_still_active(user_id: str) -> bool:
    r = get_redis_client()
    if not r:
        return False
    if r.sismember(ACTIVE_USERS, user_id):
        return True
    return False

def remove_inactive(user_id: str) -> None:
    r = get_redis_client()
    if not r:
        return
    try:
        for user in r.smembers(ACTIVE_USERS):
            if not r.exists(f"session_start:{user}"):
                r.srem(ACTIVE_USERS, user)
    except Exception as e:
        print(f"Error removing inactive users: {e}")
    
def get_active_users() -> list:
    r = get_redis_client()
    if not r:
        return []
    return r.smembers(ACTIVE_USERS)

def get_active_users_count() -> int:
    r = get_redis_client()
    if not r:
        return 0
    remove_inactive(None)
    return r.scard(ACTIVE_USERS)
