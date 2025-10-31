from time import time
import redis
from src.event_service.user_analytics.analytics_config import AUTH_TTL_SECONDS, get_redis_client

ACTIVE_USERS = "active_users"



def record_event_start(user_id: str) -> None:
    r = get_redis_client()
    if not r:
        # Redis not available; skip recording (safe no-op)
        return
    now = int(time())
    try:
        r.setex(f"session_start:{user_id}", AUTH_TTL_SECONDS, now)
        r.sadd(ACTIVE_USERS, user_id)
    except (redis.exceptions.ConnectionError, Exception):
        # If Redis connection fails mid-call, treat as no-op
        return

def user_still_active(user_id: str) -> bool:
    r = get_redis_client()
    if not r:
        return False
    try:
        if r.sismember(ACTIVE_USERS, user_id):
            return True
        return False
    except (redis.exceptions.ConnectionError, Exception):
        return False

def remove_inactive(user_id: str) -> None:
    r = get_redis_client()
    if not r:
        return
    try:
        for user in r.smembers(ACTIVE_USERS):
            try:
                if not r.exists(f"session_start:{user}"):
                    r.srem(ACTIVE_USERS, user)
            except (redis.exceptions.ConnectionError, Exception):
                # stop processing if the connection fails
                break
    except Exception as e:
        print(f"Error removing inactive users: {e}")
    
def get_active_users() -> list:
    r = get_redis_client()
    if not r:
        return []
    try:
        return r.smembers(ACTIVE_USERS)
    except (redis.exceptions.ConnectionError, Exception):
        return []

def get_active_users_count() -> int:
    r = get_redis_client()
    if not r:
        return 0
    try:
        remove_inactive(None)
        return r.scard(ACTIVE_USERS)
    except (redis.exceptions.ConnectionError, Exception):
        return 0
