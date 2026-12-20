
from backend.realtime.redis_client import (
    redis_client,
    check_redis_connection
)


def test_connection():
    assert check_redis_connection() is True


def test_set_get_delete():
    redis_client.set("warmconnect:test", "connected", ex=30)

    assert redis_client.get("warmconnect:test") == "connected"

    redis_client.delete("warmconnect:test")


if __name__ == "__main__":
    test_connection()
    test_set_get_delete()
    print("Redis connection tests passed!")
