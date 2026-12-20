import json

from backend.auth.auth_service import register_user, login_user
from backend.auth.protected import protect_endpoint


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "http://localhost:3000",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        },
        "body": json.dumps(body, default=str),
    }


def parse_body(event):
    try:
        body = json.loads(event.get("body") or "{}")
    except (json.JSONDecodeError, TypeError):
        raise ValueError("Invalid JSON request body")

    if not isinstance(body, dict):
        raise ValueError("Request body must be a JSON object")

    return body


def lambda_handler(event, context):
    try:
        path = event.get("path", "").rstrip("/")
        method = event.get("httpMethod", "")

        if method == "OPTIONS":
            return response(200, {
                "success": True,
                "message": "CORS preflight successful",
            })

        # POST /auth/register
        if method == "POST" and path.endswith("/auth/register"):
            body = parse_body(event)

            password = body.get("password")

            if not isinstance(password, str):
                raise ValueError("Password must be a string")

            user = register_user(
                name=body.get("name", ""),
                email=body.get("email", ""),
                password=password,
                role=body.get("role", ""),
                phone=body.get("phone", ""),
                organization_name=body.get("organization_name", ""),
                address=body.get("address", ""),
                latitude=body.get("latitude"),
                longitude=body.get("longitude"),
            )

            return response(201, {
                "success": True,
                "message": "Registration successful",
                "user": user,
            })

        # POST /auth/login
        if method == "POST" and path.endswith("/auth/login"):
            body = parse_body(event)

            password = body.get("password")

            if not isinstance(password, str):
                raise ValueError("Password must be a string")

            result = login_user(
                email=body.get("email", ""),
                password=password,
            )

            return response(200, {
                "success": True,
                "message": "Login successful",
                **result,
            })

        # GET /auth/me
        if method == "GET" and path.endswith("/auth/me"):
            user = protect_endpoint(
                headers=event.get("headers", {}),
            )

            return response(200, {
                "success": True,
                "message": "Authenticated user retrieved successfully",
                "user": {
                    "user_id": user.get("user_id"),
                    "name": user.get("name"),
                    "email": user.get("email"),
                    "phone": user.get("phone"),
                    "role": user.get("role"),
                    "is_active": user.get("is_active"),
                    "created_at": user.get("created_at"),
                },
            })

        # GET /auth/admin-check
        if method == "GET" and path.endswith("/auth/admin-check"):
            user = protect_endpoint(
                headers=event.get("headers", {}),
                allowed_roles=["admin"],
            )

            return response(200, {
                "success": True,
                "message": "Admin access verified",
                "user": {
                    "user_id": user.get("user_id"),
                    "name": user.get("name"),
                    "email": user.get("email"),
                    "role": user.get("role"),
                    "is_active": user.get("is_active"),
                },
            })

        if method not in ["GET", "POST"]:
            return response(405, {
                "success": False,
                "message": "Method not allowed",
            })

        return response(404, {
            "success": False,
            "message": f"Endpoint not found: {method} {path}",
        })

    except PermissionError as exc:
        return response(401, {
            "success": False,
            "message": str(exc),
        })

    except ValueError as exc:
        return response(400, {
            "success": False,
            "message": str(exc),
        })

    except Exception as exc:
        print(f"[ERROR] AuthFunction: {exc}", flush=True)

        return response(500, {
            "success": False,
            "message": "Internal server error",
        })