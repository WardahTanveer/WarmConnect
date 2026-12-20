
import json
import re
from decimal import Decimal

from botocore.exceptions import ClientError

from backend.auth.protected import protect_endpoint
from backend.database.repositories import (
    admin_update_report_status,
    set_user_active_status,
)
from backend.database.db_client import dynamodb


# --------------------------------------------------
# DYNAMODB TABLES
# --------------------------------------------------

reports_table = dynamodb.Table("AssistanceReports")
shelter_requests_table = dynamodb.Table("ShelterRequests")
users_table = dynamodb.Table("Users")
collection_centres_table = dynamodb.Table("CollectionCentres")


# --------------------------------------------------
# JSON RESPONSE
# --------------------------------------------------

def json_serializer(value):
    if isinstance(value, Decimal):
        if value % 1 == 0:
            return int(value)
        return float(value)

    raise TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable"
    )


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "http://localhost:3000",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,PATCH,OPTIONS",
        },
        "body": json.dumps(body, default=json_serializer),
    }


# --------------------------------------------------
# REQUEST BODY
# --------------------------------------------------

def parse_body(event):
    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        raise ValueError("Invalid JSON request body")

    if not isinstance(body, dict):
        raise ValueError("Request body must be a JSON object")

    return body


# --------------------------------------------------
# PAGINATED COUNT
# --------------------------------------------------

def count_items(table):
    total = 0
    scan_kwargs = {"Select": "COUNT"}

    while True:
        result = table.scan(**scan_kwargs)
        total += result.get("Count", 0)

        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            break

        scan_kwargs["ExclusiveStartKey"] = last_key

    return total


def count_reports_by_status(status):
    total = 0
    scan_kwargs = {
        "ProjectionExpression": "#status",
        "ExpressionAttributeNames": {
            "#status": "status",
        },
    }

    while True:
        result = reports_table.scan(**scan_kwargs)

        for item in result.get("Items", []):
            if item.get("status", "").lower() == status:
                total += 1

        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            break

        scan_kwargs["ExclusiveStartKey"] = last_key

    return total


def count_high_urgency_reports():
    total = 0
    scan_kwargs = {
        "ProjectionExpression": "#urgency",
        "ExpressionAttributeNames": {
            "#urgency": "urgency",
        },
    }

    while True:
        result = reports_table.scan(**scan_kwargs)

        for item in result.get("Items", []):
            if item.get("urgency", "").lower() in ("high", "critical"):
                total += 1

        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            break

        scan_kwargs["ExclusiveStartKey"] = last_key

    return total


# --------------------------------------------------
# ADMIN OVERVIEW
# --------------------------------------------------

def get_admin_overview():
    return {
        "success": True,
        "message": "Admin overview retrieved successfully",
        "overview": {
            "total_reports": count_items(reports_table),
            "pending_reports": count_reports_by_status("pending"),
            "approved_reports": count_reports_by_status("approved"),
            "rejected_reports": count_reports_by_status("rejected"),
            "resolved_reports": count_reports_by_status("resolved"),
            "high_urgency_reports": count_high_urgency_reports(),
            "total_shelter_requests": count_items(shelter_requests_table),
            "total_users": count_items(users_table),
            "total_collection_centres": count_items(collection_centres_table),
        },
    }


# --------------------------------------------------
# PAGINATED SCANS
# --------------------------------------------------

def scan_all(table, scan_kwargs=None):
    items = []
    scan_kwargs = dict(scan_kwargs or {})

    while True:
        result = table.scan(**scan_kwargs)
        items.extend(result.get("Items", []))

        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            break

        scan_kwargs["ExclusiveStartKey"] = last_key

    return items


# --------------------------------------------------
# ADMIN REPORTS
# --------------------------------------------------

def get_all_assistance_reports():
    reports = scan_all(reports_table)

    reports.sort(
        key=lambda item: item.get("created_at", ""),
        reverse=True,
    )

    return {
        "success": True,
        "message": "All assistance reports retrieved successfully",
        "total": len(reports),
        "reports": reports,
    }


def update_report_status(report_id, body):
    if not report_id:
        raise ValueError("Report ID is required")

    if set(body) != {"status"}:
        raise ValueError("Only the status field is allowed")

    status = body.get("status")

    if not isinstance(status, str):
        raise ValueError("Status must be a string")

    status = status.strip().lower()

    if status not in {"approved", "rejected", "resolved"}:
        raise ValueError(
            "Invalid status. Allowed values: approved, rejected, resolved"
        )

    updated_report = admin_update_report_status(report_id, status)

    if not updated_report:
        return 404, {
            "success": False,
            "message": "Assistance report not found",
        }

    return 200, {
        "success": True,
        "message": "Assistance report status updated successfully",
        "report": updated_report,
    }


# --------------------------------------------------
# ADMIN SHELTER REQUESTS
# --------------------------------------------------

def get_all_shelter_requests():
    requests = scan_all(shelter_requests_table)

    requests.sort(
        key=lambda item: item.get("created_at", ""),
        reverse=True,
    )

    return {
        "success": True,
        "message": "All shelter requests retrieved successfully",
        "total": len(requests),
        "requests": requests,
    }


# --------------------------------------------------
# ADMIN USERS
# --------------------------------------------------

def get_all_users():
    users = scan_all(
        users_table,
        {
            "ProjectionExpression": (
                "user_id, #name, email, #role, "
                "is_active, created_at"
            ),
            "ExpressionAttributeNames": {
                "#name": "name",
                "#role": "role",
            },
        },
    )

    users.sort(
        key=lambda item: item.get("created_at", ""),
        reverse=True,
    )

    return {
        "success": True,
        "message": "All registered users retrieved successfully",
        "total": len(users),
        "users": users,
    }


def update_user_status(user_id, body, admin_user):
    if not user_id:
        raise ValueError("User ID is required")

    if set(body) != {"is_active"}:
        raise ValueError("Only the is_active field is allowed")

    is_active = body.get("is_active")

    if not isinstance(is_active, bool):
        raise ValueError("is_active must be a boolean")

    if user_id == admin_user.get("user_id") and not is_active:
        raise ValueError("You cannot deactivate your own account")

    updated_user = set_user_active_status(user_id, is_active)

    if not updated_user:
        return 404, {
            "success": False,
            "message": "User not found",
        }

    # Never expose password hashes.
    updated_user.pop("password_hash", None)

    return 200, {
        "success": True,
        "message": "User account status updated successfully",
        "user": updated_user,
    }


# --------------------------------------------------
# LAMBDA HANDLER
# --------------------------------------------------

def lambda_handler(event, context):
    try:
        path = event.get("path", "").rstrip("/")
        method = event.get("httpMethod", "").upper()

        if method == "OPTIONS":
            return response(200, {
                "success": True,
                "message": "CORS preflight successful",
            })

        get_routes = {
            "/admin/overview",
            "/admin/reports",
            "/admin/users",
            "/admin/shelter-requests",
        }

        report_match = re.fullmatch(
            r"/admin/reports/([^/]+)/status",
            path,
        )

        user_match = re.fullmatch(
            r"/admin/users/([^/]+)/status",
            path,
        )

        if method == "GET" and path not in get_routes:
            return response(404, {
                "success": False,
                "message": "Endpoint not found",
            })

        if method == "PATCH" and not (report_match or user_match):
            return response(404, {
                "success": False,
                "message": "Endpoint not found",
            })

        if method not in {"GET", "PATCH"}:
            return response(405, {
                "success": False,
                "message": "Method not allowed",
            })

        admin_user = protect_endpoint(
            headers=event.get("headers", {}),
            allowed_roles=["admin"],
        )

        if method == "GET":
            if path == "/admin/overview":
                return response(200, get_admin_overview())

            if path == "/admin/reports":
                return response(200, get_all_assistance_reports())

            if path == "/admin/shelter-requests":
                return response(200, get_all_shelter_requests())

            if path == "/admin/users":
                return response(200, get_all_users())

        body = parse_body(event)

        if report_match:
            report_id = report_match.group(1)
            status_code, result = update_report_status(
                report_id,
                body,
            )
            return response(status_code, result)

        if user_match:
            user_id = user_match.group(1)
            status_code, result = update_user_status(
                user_id,
                body,
                admin_user,
            )
            return response(status_code, result)

        return response(404, {
            "success": False,
            "message": "Admin endpoint not found",
        })

    except PermissionError as exc:
        return response(403, {
            "success": False,
            "message": str(exc),
        })

    except ValueError as exc:
        return response(400, {
            "success": False,
            "message": str(exc),
        })

    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code")

        if error_code == "ConditionalCheckFailedException":
            return response(409, {
                "success": False,
                "message": "The record changed. Refresh and try again.",
            })

        print(f"[ERROR] AdminFunction DynamoDB error: {exc}", flush=True)

        return response(500, {
            "success": False,
            "message": "Failed to retrieve or update admin data",
        })

    except Exception as exc:
        print(f"[ERROR] AdminFunction: {exc}", flush=True)

        return response(500, {
            "success": False,
            "message": "Internal server error",
        })
