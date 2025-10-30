import os
import redis

# Configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
# Redis client (use from_url so REDIS_URL works with Docker)
def get_redis_client():
    try:
        client = redis.from_url(REDIS_URL, decode_responses=True)
        return client
    except redis.ConnectionError as e:
        print(f"There is a connection error: {e}")
        return None


r = get_redis_client()
# time (seconds) after which a user is considered inactive
AUTH_TTL_SECONDS = int(os.getenv("AUTH_TTL_SECONDS", 600))


