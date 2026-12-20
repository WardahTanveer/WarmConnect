
import json
from decimal import Decimal

from backend.auth.token_utils import create_access_token
from backend.database.db_client import dynamodb
from backend.functions.reports.app import lambda_handler


reports_table = dynamodb.Table("AssistanceReports")

REPORTER_ID = "USR-RICH-REPORTER-001"
OTHER_REPORTER_ID = "USR-RICH-SHELTER-001"

reporter_token = create_access_token(
    REPORTER_ID,
    "reporter",
)

other_token = create_access_token(
    OTHER_REPORTER_ID,
    "shelter",
)


def make_event(method, path, body=None, token=reporter_token):
    return {
        "httpMethod": method,
        "path": path,
        "headers": {
            "Authorization": f"Bearer {token}",
        },
        "body": json.dumps(body) if body is not None else None,
    }


def invoke(method, path, body=None, token=reporter_token):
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


def cleanup(report_ids):
    for report_id in report_ids:
        reports_table.delete_item(
            Key={"report_id": report_id}
        )


def run_tests():
    created_ids = []

    try:
        # CREATE REPORT

        result = invoke(
            "POST",
            "/reports",
            {
                "category": "food",
                "description": "Temporary integration test report",
                "address": "Test Address, New Delhi",
                "latitude": 28.6139,
                "longitude": 77.2090,
                "urgency": "high",
            },
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 201,
            "Report creation",
        )

        report = data["report"]
        report_id = report["report_id"]
        created_ids.append(report_id)

        check(
            report["reporter_id"] == REPORTER_ID,
            "Reporter identity assigned from authentication",
        )

        check(
            report["status"] == "pending",
            "New report defaults to pending",
        )

        check(
            "created_at" in report
            and "status_updated_at" in report,
            "Report timestamps generated",
        )

        # INVALID REPORT DATA

        result = invoke(
            "POST",
            "/reports",
            {
                "category": "food",
                "description": "Missing coordinates and urgency",
                "address": "Test Address",
            },
        )

        check(
            result["statusCode"] == 400,
            "Missing required fields rejected",
        )

        result = invoke(
            "POST",
            "/reports",
            {
                "category": "food",
                "description": "Invalid latitude",
                "address": "Test Address",
                "latitude": 120,
                "longitude": 77,
                "urgency": "high",
            },
        )

        check(
            result["statusCode"] == 400,
            "Invalid coordinates rejected",
        )

        result = invoke(
            "POST",
            "/reports",
            {
                "category": "food",
                "description": "Protected field injection",
                "address": "Test Address",
                "latitude": 28,
                "longitude": 77,
                "urgency": "high",
                "reporter_id": OTHER_REPORTER_ID,
            },
        )

        check(
            result["statusCode"] == 400,
            "Protected field injection rejected",
        )

        # LIST OWN REPORTS

        result = invoke(
            "GET",
            "/reports/my",
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 200,
            "Reporter report listing",
        )

        check(
            any(
                item["report_id"] == report_id
                for item in data["reports"]
            ),
            "Created report appears in reporter listing",
        )

        # GET SINGLE REPORT

        result = invoke(
            "GET",
            f"/reports/{report_id}",
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 200
            and data["report"]["report_id"] == report_id,
            "Retrieve own report",
        )

        # OTHER USER ACCESS

        result = invoke(
            "GET",
            f"/reports/{report_id}",
            token=other_token,
        )

        check(
            result["statusCode"] == 403,
            "Other user's report access denied",
        )

        # UPDATE OWN PENDING REPORT

        result = invoke(
            "PATCH",
            f"/reports/{report_id}",
            {
                "description": "Updated integration test description",
                "urgency": "medium",
            },
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 200,
            "Update own pending report",
        )

        check(
            data["report"]["description"]
            == "Updated integration test description",
            "Report description updated",
        )

        check(
            data["report"]["urgency"] == "medium",
            "Report urgency updated",
        )

        # PROTECTED FIELD UPDATE

        result = invoke(
            "PATCH",
            f"/reports/{report_id}",
            {
                "status": "approved",
            },
        )

        check(
            result["statusCode"] == 400,
            "Reporter cannot change report status",
        )

        # OTHER USER UPDATE

        result = invoke(
            "PATCH",
            f"/reports/{report_id}",
            {
                "description": "Unauthorized update",
            },
            token=other_token,
        )

        check(
            result["statusCode"] == 403,
            "Other user cannot update report",
        )

        # NON-PENDING REPORT UPDATE

        approved_report = {
            "report_id": "REP-RICH-001",
            "description": "Should not be editable",
        }

        result = invoke(
            "PATCH",
            f"/reports/{approved_report['report_id']}",
            {
                "description": "Unauthorized status update",
            },
        )

        check(
            result["statusCode"] == 409,
            "Approved report editing rejected",
        )

        # MISSING REPORT

        result = invoke(
            "GET",
            "/reports/REP-NONEXISTENT-999",
        )

        check(
            result["statusCode"] == 404,
            "Missing report returns 404",
        )

        # AUTHENTICATION

        result = invoke(
            "GET",
            "/reports/my",
            token="invalid.token.value",
        )

        check(
            result["statusCode"] == 403,
            "Invalid token rejected",
        )

        result = lambda_handler(
            {
                "httpMethod": "GET",
                "path": "/reports/my",
                "headers": {},
                "body": None,
            },
            None,
        )

        check(
            result["statusCode"] == 403,
            "Missing authorization rejected",
        )

        print("\nAll Reporter integration tests passed.")

    finally:
        cleanup(created_ids)
        print("Temporary test reports cleaned up.")


if __name__ == "__main__":
    run_tests()
