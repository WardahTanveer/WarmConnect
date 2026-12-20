# Temp terminal secret:
# $bytes = New-Object byte[] 32
# $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
# $rng.GetBytes($bytes)
# $env:WARMCONNECT_OTP_SECRET = [Convert]::ToBase64String($bytes)
# $rng.Dispose()
# $env:WARMCONNECT_OTP_SECRET.Length
# gives 44


import hashlib
import hmac
import os
import secrets
from uuid import uuid4

import backend.config
from backend.realtime.redis_client import redis_client

OTP_TTL = 300
MAX_ATTEMPTS = 5

def get_otp_secret():
    secret = os.getenv("WARMCONNECT_OTP_SECRET")
    if not secret or len(secret) < 32:
        raise RuntimeError(
            "WARMCONNECT_OTP_SECRET must contain at least 32 characters"
        )
    return secret.encode("utf-8")

def get_otp_key(delivery_id):
    return f"warmconnect:delivery:{delivery_id}:otp"

def hash_otp(delivery_id, otp):
    message = f"{delivery_id}:{otp}".encode("utf-8")
    return hmac.new(
        get_otp_secret(),
        message,
        hashlib.sha256
    ).hexdigest()

def generate_confirmation_otp(delivery_id):
    if not delivery_id:
        raise ValueError("Delivery ID is required")

    otp = f"{secrets.randbelow(1000000):06d}"
    otp_hash = hash_otp(delivery_id, otp)
    key = get_otp_key(delivery_id)

    with redis_client.pipeline(transaction=True) as pipe:
        pipe.delete(key)
        pipe.hset(
            key,
            mapping={
                "otp_hash": otp_hash,
                "attempts": 0,
                "state": "pending"
            }
        )
        pipe.expire(key, OTP_TTL)
        pipe.execute()

    return {
        "delivery_id": delivery_id,
        "otp": otp,
        "expires_in": OTP_TTL
    }

RESERVE_OTP_SCRIPT = """
local stored_hash = redis.call("HGET", KEYS[1], "otp_hash")
if not stored_hash then return -1 end

local state = redis.call("HGET", KEYS[1], "state")
if state == "reserved" then return -3 end

local attempts = redis.call("HINCRBY", KEYS[1], "attempts", 1)

if attempts > tonumber(ARGV[2]) then
    redis.call("DEL", KEYS[1])
    return -2
end

if stored_hash ~= ARGV[1] then
    if attempts >= tonumber(ARGV[2]) then
        redis.call("DEL", KEYS[1])
        return -2
    end
    return 0
end

redis.call("HSET", KEYS[1],
    "state", "reserved",
    "reservation_id", ARGV[3]
)
return 1
"""

CONSUME_OTP_SCRIPT = """
local state = redis.call("HGET", KEYS[1], "state")
local reservation_id = redis.call("HGET", KEYS[1], "reservation_id")

if state ~= "reserved" or reservation_id ~= ARGV[1] then
    return 0
end

redis.call("DEL", KEYS[1])
return 1
"""

RELEASE_OTP_SCRIPT = """
local state = redis.call("HGET", KEYS[1], "state")
local reservation_id = redis.call("HGET", KEYS[1], "reservation_id")

if state ~= "reserved" or reservation_id ~= ARGV[1] then
    return 0
end

redis.call("HSET", KEYS[1], "state", "pending")
redis.call("HDEL", KEYS[1], "reservation_id")
return 1
"""

def reserve_confirmation_otp(delivery_id, otp, reservation_id):
    if (
        not delivery_id
        or not isinstance(otp, str)
        or len(otp) != 6
        or not otp.isdigit()
        or not isinstance(reservation_id, str)
        or not reservation_id
    ):
        return False

    candidate_hash = hash_otp(delivery_id, otp)

    result = redis_client.eval(
        RESERVE_OTP_SCRIPT,
        1,
        get_otp_key(delivery_id),
        candidate_hash,
        MAX_ATTEMPTS,
        reservation_id
    )

    return result == 1

def consume_confirmation_otp(delivery_id, reservation_id):
    if not delivery_id or not reservation_id:
        return False

    result = redis_client.eval(
        CONSUME_OTP_SCRIPT,
        1,
        get_otp_key(delivery_id),
        reservation_id
    )

    return result == 1

def release_confirmation_otp(delivery_id, reservation_id):
    if not delivery_id or not reservation_id:
        return False

    result = redis_client.eval(
        RELEASE_OTP_SCRIPT,
        1,
        get_otp_key(delivery_id),
        reservation_id
    )

    return result == 1

def verify_confirmation_otp(delivery_id, otp):
    reservation_id = str(uuid4())

    if not reserve_confirmation_otp(
        delivery_id,
        otp,
        reservation_id
    ):
        return False

    return consume_confirmation_otp(
        delivery_id,
        reservation_id
    )
