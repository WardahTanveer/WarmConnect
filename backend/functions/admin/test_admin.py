
import json
from uuid import uuid4
from datetime import datetime, timezone
from decimal import Decimal

from backend.auth.token_utils import create_access_token
from backend.database.db_client import dynamodb
from backend.functions.admin.app import lambda_handler


users_table = dynamodb.Table("Users")
reports_table = dynamodb.Table("AssistanceReports")
requests_table = dynamodb.Table("ShelterRequests")
centres_table = dynamodb.Table("CollectionCentres")


TEST_PREFIX = f"TEST-ADMIN-{uuid4().hex[:10]}"

ADMIN_ID = f"{TEST_PREFIX}-ADMIN"
OTHER_ADMIN_ID = f"{TEST_PREFIX}-ADMIN2"
REPORTER_ID = f"{TEST_PREFIX}-REPORTER"
REPORT_ID = f"{TEST_PREFIX}-REPORT"
REJECTED_REPORT_ID = f"{TEST_PREFIX}-REJECTED"
REQUEST_ID = f"{TEST_PREFIX}-REQUEST"
CENTRE_ID = f"{TEST_PREFIX}-CENTRE"

admin_token = create_access_token(ADMIN_ID, "admin")
other_admin_token = create_access_token(OTHER_ADMIN_ID, "admin")
reporter_token = create_access_token(REPORTER_ID, "reporter")


def make_event(method, path, body=None, token=admin_token):
    return {
        "httpMethod": method,
        "path": path,
        "headers": {
            "Authorization": f"Bearer {token}",
        },
        "body": json.dumps(body) if body is not None else None,
    }


def invoke(method, path, body=None, token=admin_token):
    return lambda_handler(
        make_event(method, path, body, token),
        None,
    )


def parse_response(result):
    return json.loads(result["body"])


def check(condition, message):
    if not condition:
        raise AssertionError(message)

    print(f"{message}: PASS")


def put_test_records():
    now = datetime.now(timezone.utc).isoformat()

    test_users = [
        {
            "user_id": ADMIN_ID,
            "name": "Test Admin",
            "email": f"{ADMIN_ID}@test.local",
            "password_hash": "test-hash",
            "role": "admin",
            "is_active": True,
            "created_at": now,
        },
        {
            "user_id": OTHER_ADMIN_ID,
            "name": "Test Admin Two",
            "email": f"{OTHER_ADMIN_ID}@test.local",
            "password_hash": "test-hash",
            "role": "admin",
            "is_active": True,
            "created_at": now,
        },
        {
            "user_id": REPORTER_ID,
            "name": "Test Reporter",
            "email": f"{REPORTER_ID}@test.local",
            "password_hash": "test-hash",
            "role": "reporter",
            "is_active": True,
            "created_at": now,
        },
    ]

    for user in test_users:
        users_table.put_item(Item=user)

    test_reports = [
        {
            "report_id": REPORT_ID,
            "reporter_id": REPORTER_ID,
            "category": "food",
            "description": "Temporary admin test report",
            "address": "Test Address",
            "latitude": Decimal("28.6139"),
            "longitude": Decimal("77.2090"),
            "urgency": "high",
            "status": "pending",
            "created_at": now,
            "status_updated_at": now,
        },
        {
            "report_id": REJECTED_REPORT_ID,
            "reporter_id": REPORTER_ID,
            "category": "food",
            "description": "Temporary rejected report",
            "address": "Test Address",
            "latitude": Decimal("28.6139"),
            "longitude": Decimal("77.2090"),
            "urgency": "normal",
            "status": "rejected",
            "created_at": now,
            "status_updated_at": now,
        },
    ]

    for report in test_reports:
        reports_table.put_item(Item=report)

    requests_table.put_item(
        Item={
            "request_id": REQUEST_ID,
            "shelter_id": f"{TEST_PREFIX}-SHELTER",
            "source_report_id": None,
            "item_name": "Rice",
            "category": "food",
            "quantity": 30,
            "allocated_quantity": 0,
            "fulfilled_quantity": 0,
            "urgency": "normal",
            "address": "Test Address",
            "latitude": Decimal("28.6139"),
            "longitude": Decimal("77.2090"),
            "status": "open",
            "created_at": now,
        }
    )

    centres_table.put_item(
        Item={
            "centre_id": CENTRE_ID,
            "name": "Temporary Test Centre",
            "owner_id": REPORTER_ID,
            "address": "Test Address",
            "latitude": Decimal("28.6139"),
            "longitude": Decimal("77.2090"),
            "created_at": now,
        }
    )


def cleanup():
    for user_id in [ADMIN_ID, OTHER_ADMIN_ID, REPORTER_ID]:
        users_table.delete_item(Key={"user_id": user_id})

    for report_id in [REPORT_ID, REJECTED_REPORT_ID]:
        reports_table.delete_item(Key={"report_id": report_id})

    requests_table.delete_item(Key={"request_id": REQUEST_ID})
    centres_table.delete_item(Key={"centre_id": CENTRE_ID})


def run_tests():
    try:
        put_test_records()

        # ADMIN AUTHORIZATION

        result = invoke("GET", "/admin/overview")

        check(
            result["statusCode"] == 200,
            "Admin overview access",
        )

        result = invoke(
            "GET",
            "/admin/overview",
            token=reporter_token,
        )

        check(
            result["statusCode"] == 403,
            "Non-admin access rejected",
        )

        result = invoke(
            "GET",
            "/admin/overview",
            token="invalid-token",
        )

        check(
            result["statusCode"] == 403,
            "Invalid token rejected",
        )

        # ADMIN OVERVIEW

        result = invoke("GET", "/admin/overview")
        data = parse_response(result)["overview"]

        check(
            "rejected_reports" in data,
            "Overview includes rejected report count",
        )

        check(
            data["total_reports"] >= 2,
            "Overview counts assistance reports",
        )

        check(
            data["total_shelter_requests"] >= 1,
            "Overview counts shelter requests",
        )

        check(
            data["total_users"] >= 3,
            "Overview counts users",
        )

        check(
            data["total_collection_centres"] >= 1,
            "Overview counts collection centres",
        )

        # REPORT LIST

        result = invoke("GET", "/admin/reports")
        data = parse_response(result)

        check(
            result["statusCode"] == 200,
            "Admin report listing",
        )

        check(
            any(
                report["report_id"] == REPORT_ID
                for report in data["reports"]
            ),
            "Report list includes test report",
        )

        # REPORT STATUS TRANSITIONS

        result = invoke(
            "PATCH",
            f"/admin/reports/{REPORT_ID}/status",
            {"status": "approved"},
        )

        check(
            result["statusCode"] == 200,
            "Pending report can be approved",
        )

        report = parse_response(result)["report"]

        check(
            report["status"] == "approved",
            "Report approval persisted",
        )

        check(
            "status_updated_at" in report,
            "Report status update timestamp maintained",
        )

        result = invoke(
            "PATCH",
            f"/admin/reports/{REPORT_ID}/status",
            {"status": "resolved"},
        )

        check(
            result["statusCode"] == 200,
            "Approved report can be resolved",
        )

        check(
            parse_response(result)["report"]["status"] == "resolved",
            "Report resolution persisted",
        )

        result = invoke(
            "PATCH",
            f"/admin/reports/{REJECTED_REPORT_ID}/status",
            {"status": "approved"},
        )

        check(
            result["statusCode"] == 400,
            "Rejected report cannot be approved",
        )

        result = invoke(
            "PATCH",
            f"/admin/reports/{REPORT_ID}/status",
            {"status": "rejected"},
        )

        check(
            result["statusCode"] == 400,
            "Resolved report cannot be rejected",
        )

        result = invoke(
            "PATCH",
            f"/admin/reports/{REPORT_ID}/status",
            {"status": "invalid"},
        )

        check(
            result["statusCode"] == 400,
            "Invalid report status rejected",
        )

        result = invoke(
            "PATCH",
            f"/admin/reports/{REPORT_ID}/status",
            {"status": "approved", "extra": "value"},
        )

        check(
            result["statusCode"] == 400,
            "Unexpected report update fields rejected",
        )

        result = invoke(
            "PATCH",
            f"/admin/reports/{TEST_PREFIX}-MISSING/status",
            {"status": "approved"},
        )

        check(
            result["statusCode"] == 404,
            "Missing report returns 404",
        )

        # SHELTER REQUEST LIST

        result = invoke("GET", "/admin/shelter-requests")
        data = parse_response(result)

        check(
            result["statusCode"] == 200,
            "Admin shelter request listing",
        )

        check(
            any(
                request["request_id"] == REQUEST_ID
                for request in data["requests"]
            ),
            "Shelter request list includes test request",
        )

        # USER LIST

        result = invoke("GET", "/admin/users")
        data = parse_response(result)

        check(
            result["statusCode"] == 200,
            "Admin user listing",
        )

        listed_user = next(
            user for user in data["users"]
            if user["user_id"] == REPORTER_ID
        )

        check(
            "password_hash" not in listed_user,
            "User listing does not expose password hashes",
        )

        check(
            listed_user["is_active"] is True,
            "User listing includes account status",
        )

        # USER DEACTIVATION

        result = invoke(
            "PATCH",
            f"/admin/users/{REPORTER_ID}/status",
            {"is_active": False},
        )

        check(
            result["statusCode"] == 200,
            "Admin can deactivate a user",
        )

        updated_user = parse_response(result)["user"]

        check(
            updated_user["is_active"] is False,
            "User deactivation persisted",
        )

        check(
            "password_hash" not in updated_user,
            "User update does not expose password hash",
        )

        # REACTIVATION

        result = invoke(
            "PATCH",
            f"/admin/users/{REPORTER_ID}/status",
            {"is_active": True},
        )

        check(
            result["statusCode"] == 200,
            "Admin can reactivate a user",
        )

        check(
            parse_response(result)["user"]["is_active"] is True,
            "User reactivation persisted",
        )

        # SELF-DEACTIVATION

        result = invoke(
            "PATCH",
            f"/admin/users/{ADMIN_ID}/status",
            {"is_active": False},
        )

        check(
            result["statusCode"] == 400,
            "Admin cannot deactivate own account",
        )

        # USER VALIDATION

        result = invoke(
            "PATCH",
            f"/admin/users/{REPORTER_ID}/status",
            {"is_active": "false"},
        )

        check(
            result["statusCode"] == 400,
            "Non-boolean account status rejected",
        )

        result = invoke(
            "PATCH",
            f"/admin/users/{REPORTER_ID}/status",
            {"is_active": False, "role": "admin"},
        )

        check(
            result["statusCode"] == 400,
            "Role modification rejected",
        )

        result = invoke(
            "PATCH",
            f"/admin/users/{TEST_PREFIX}-MISSING/status",
            {"is_active": False},
        )

        check(
            result["statusCode"] == 404,
            "Missing user returns 404",
        )

        # ROUTE AND METHOD VALIDATION

        result = invoke("GET", "/admin/unknown")

        check(
            result["statusCode"] == 404,
            "Unknown endpoint rejected",
        )

        result = invoke("POST", "/admin/overview")

        check(
            result["statusCode"] == 405,
            "Unsupported HTTP method rejected",
        )

        result = invoke("OPTIONS", "/admin/overview")

        check(
            result["statusCode"] == 200,
            "CORS preflight handled",
        )

        print("\nAll Admin integration tests passed.")

    finally:
        cleanup()


if __name__ == "__main__":
    run_tests()
