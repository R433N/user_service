import os
import redis

# Configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Redis client factory (do not create a client at import time).
def get_redis_client():
    try:
        client = redis.from_url(REDIS_URL, decode_responses=True)
        return client
    except Exception as e:
        # Do not raise during import or tests; return None if Redis is unreachable
        print(f"Redis connection unavailable: {e}")
        return None


# time (seconds) after which a user is considered inactive
AUTH_TTL_SECONDS = int(os.getenv("AUTH_TTL_SECONDS", 600))


