import math
from datetime import datetime, timezone

from backend.realtime.redis_client import redis_client


LOCATION_TTL = 120


def get_location_key(delivery_id):
    return f"warmconnect:delivery:{delivery_id}:location"


def validate_coordinates(latitude, longitude, accuracy=None):
    if (
        isinstance(latitude, bool)
        or not isinstance(latitude, (int, float))
        or not math.isfinite(latitude)
        or not -90 <= latitude <= 90
    ):
        raise ValueError("Invalid latitude.")

    if (
        isinstance(longitude, bool)
        or not isinstance(longitude, (int, float))
        or not math.isfinite(longitude)
        or not -180 <= longitude <= 180
    ):
        raise ValueError("Invalid longitude.")

    if accuracy is not None:
        if (
            isinstance(accuracy, bool)
            or not isinstance(accuracy, (int, float))
            or not math.isfinite(accuracy)
            or accuracy < 0
        ):
            raise ValueError("Invalid location accuracy.")


def update_delivery_location(
    delivery_id,
    latitude,
    longitude,
    accuracy=None,
):
    if not isinstance(delivery_id, str) or not delivery_id.strip():
        raise ValueError("Delivery ID is required.")

    validate_coordinates(latitude, longitude, accuracy)

    updated_at = datetime.now(timezone.utc).isoformat()

    location = {
        "delivery_id": delivery_id,
        "latitude": str(latitude),
        "longitude": str(longitude),
        "updated_at": updated_at,
    }

    if accuracy is not None:
        location["accuracy"] = str(accuracy)

    key = get_location_key(delivery_id)

    with redis_client.pipeline(transaction=True) as pipe:
        pipe.delete(key)
        pipe.hset(key, mapping=location)
        pipe.expire(key, LOCATION_TTL)
        pipe.execute()

    return {
        **location,
        "expires_in": LOCATION_TTL,
    }


def get_delivery_location(delivery_id):
    if not isinstance(delivery_id, str) or not delivery_id.strip():
        raise ValueError("Delivery ID is required.")

    location = redis_client.hgetall(
        get_location_key(delivery_id)
    )

    if not location:
        return None

    return location


def delete_delivery_location(delivery_id):
    if not isinstance(delivery_id, str) or not delivery_id.strip():
        raise ValueError("Delivery ID is required.")

    return bool(
        redis_client.delete(get_location_key(delivery_id))
    )
