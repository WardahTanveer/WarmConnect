
from backend.auth.authorization import (
    get_authenticated_user,
    require_role,
)


def extract_bearer_token(headers: dict) -> str:
    """
    Extract JWT from the Authorization: Bearer header.
    """

    headers = headers or {}

    authorization = next(
        (
            value
            for key, value in headers.items()
            if key.lower() == "authorization"
        ),
        None,
    )

    if not authorization:
        raise PermissionError("Authorization header is missing")

    parts = authorization.strip().split()

    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise PermissionError("Invalid authorization header format")

    return parts[1]


def protect_endpoint(headers: dict, allowed_roles=None):
    """
    Authenticate a request and optionally restrict allowed roles.
    """

    token = extract_bearer_token(headers)

    if allowed_roles:
        return require_role(token, allowed_roles)

    return get_authenticated_user(token)
