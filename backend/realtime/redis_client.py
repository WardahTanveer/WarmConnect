import os
import redis

import backend.config

REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379/0"
)

redis_client = redis.Redis.from_url(
    REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=3,
    socket_timeout=3,
    health_check_interval=30
)


def check_redis_connection():
    try:
        return redis_client.ping()
    except redis.RedisError:
        return False