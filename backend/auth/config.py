import os

import backend.config

JWT_SECRET_KEY = os.getenv("WARMCONNECT_JWT_SECRET")

if not JWT_SECRET_KEY:
    raise RuntimeError(
        "WARMCONNECT_JWT_SECRET environment variable is missing"
    )

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30