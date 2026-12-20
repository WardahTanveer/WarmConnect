
import json
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from botocore.exceptions import ClientError

from backend.database.repositories import (
    create_assistance_report,
    get_assistance_report,
    list_reports_by_reporter,
)
from backend.auth.protected import protect_endpoint
from backend.database.db_client import dynamodb


reports_table = dynamodb.Table("AssistanceReports")

ALLOWED_URGENCY = {
    "low",
    "normal",
    "medium",
    "high",
    "critical",
}

EDITABLE_FIELDS = {
    "category",
    "description",
    "address",
    "latitude",
    "longitude",
    "urgency",
}


# --------------------------------------------------
# JSON RESPONSE HELPER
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
            "Access-Control-Allow-Methods": "GET,POST,PATCH,OPTIONS",
        },
        "body": json.dumps(body, default=json_serializer),
    }


# --------------------------------------------------
# BODY PARSER
# --------------------------------------------------

def parse_body(event):
    try:
        body = json.loads(event.get("body") or "{}")

    except (json.JSONDecodeError, TypeError):
        return None, response(400, {
            "success": False,
            "message": "Invalid JSON request body",
        })

    if not isinstance(body, dict):
        return None, response(400, {
            "success": False,
            "message": "Request body must be a JSON object",
        })

    return body, None


# --------------------------------------------------
# REPORT VALIDATION
# --------------------------------------------------

def validate_report_data(body, partial=False):
    unknown_fields = set(body) - EDITABLE_FIELDS

    if unknown_fields:
        return (
            False,
            f"Unsupported fields: {', '.join(sorted(unknown_fields))}",
        )

    if partial and not body:
        return False, "At least one field must be provided"

    if not partial:
        required_fields = EDITABLE_FIELDS

        missing_fields = [
            field
            for field in required_fields
            if field not in body
        ]

        if missing_fields:
            return (
                False,
                f"Missing required fields: {', '.join(sorted(missing_fields))}",
            )

    for field in ("category", "description", "address"):
        if field in body:
            if not isinstance(body[field], str):
                return False, f"{field} must be a string"

            body[field] = body[field].strip()

            if not body[field]:
                return False, f"{field} cannot be empty"

    if "urgency" in body:
        if not isinstance(body["urgency"], str):
            return False, "urgency must be a string"

        body["urgency"] = body["urgency"].strip().lower()

        if body["urgency"] not in ALLOWED_URGENCY:
            return False, "Invalid urgency level"

    for field, minimum, maximum in (
        ("latitude", -90, 90),
        ("longitude", -180, 180),
    ):
        if field not in body:
            continue

        value = body[field]

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False, f"{field} must be a number"

        try:
            coordinate = Decimal(str(value))

        except (InvalidOperation, ValueError):
            return False, f"{field} must be a valid number"

        if not coordinate.is_finite():
            return False, f"{field} must be a finite number"

        if not Decimal(str(minimum)) <= coordinate <= Decimal(str(maximum)):
            return (
                False,
                f"{field} must be between {minimum} and {maximum}",
            )

        body[field] = coordinate

    return True, None


# --------------------------------------------------
# LAMBDA HANDLER
# --------------------------------------------------

def lambda_handler(event, context):

    try:
        path = event.get("path", "").rstrip("/")
        method = event.get("httpMethod", "").upper()

        # CORS PREFLIGHT

        if method == "OPTIONS":
            return response(200, {
                "success": True,
                "message": "CORS preflight successful",
            })

        # AUTHENTICATION

        user = protect_endpoint(
            headers=event.get("headers") or {},
            allowed_roles=["reporter"],
        )

        reporter_id = user["user_id"]

        # POST /reports
        # CREATE ASSISTANCE REPORT

        if method == "POST" and path.endswith("/reports"):

            body, error_response = parse_body(event)

            if error_response:
                return error_response

            valid, message = validate_report_data(body)

            if not valid:
                return response(400, {
                    "success": False,
                    "message": message,
                })

            report_item = {
                "report_id": f"REP-{uuid4().hex[:12].upper()}",
                "reporter_id": reporter_id,
                **body,
            }

            try:
                report = create_assistance_report(report_item)

            except ClientError as exc:
                print(f"[ERROR] Create report: {exc}", flush=True)

                return response(500, {
                    "success": False,
                    "message": "Failed to create assistance report",
                })

            return response(201, {
                "success": True,
                "message": "Assistance report created successfully",
                "report": report,
            })

        # GET /reports/my
        # GET REPORTER'S OWN REPORTS

        if method == "GET" and path.endswith("/reports/my"):

            reports = list_reports_by_reporter(reporter_id)

            return response(200, {
                "success": True,
                "message": "Reports retrieved successfully",
                "count": len(reports),
                "reports": reports,
            })

        # GET /reports/{report_id}
        # GET SINGLE REPORT

        if method == "GET" and path.startswith("/reports/"):

            report_id = path.split("/")[-1]

            report = get_assistance_report(report_id)

            if not report:
                return response(404, {
                    "success": False,
                    "message": "Report not found",
                })

            if report.get("reporter_id") != reporter_id:
                return response(403, {
                    "success": False,
                    "message": "You are not authorized to access this report",
                })

            return response(200, {
                "success": True,
                "message": "Report retrieved successfully",
                "report": report,
            })

        # PATCH /reports/{report_id}
        # UPDATE OWN PENDING REPORT

        if method == "PATCH" and path.startswith("/reports/"):

            report_id = path.split("/")[-1]

            report = get_assistance_report(report_id)

            if not report:
                return response(404, {
                    "success": False,
                    "message": "Report not found",
                })

            if report.get("reporter_id") != reporter_id:
                return response(403, {
                    "success": False,
                    "message": "You are not authorized to update this report",
                })

            if report.get("status") != "pending":
                return response(409, {
                    "success": False,
                    "message": "Only pending reports can be edited",
                })

            body, error_response = parse_body(event)

            if error_response:
                return error_response

            valid, message = validate_report_data(
                body,
                partial=True,
            )

            if not valid:
                return response(400, {
                    "success": False,
                    "message": message,
                })

            update_parts = []
            expression_values = {
                ":owner": reporter_id,
                ":pending": "pending",
            }
            expression_names = {
                "#status": "status",
            }

            for index, (field, value) in enumerate(body.items()):
                name_placeholder = f"#field{index}"
                value_placeholder = f":value{index}"

                update_parts.append(
                    f"{name_placeholder} = {value_placeholder}"
                )

                expression_names[name_placeholder] = field
                expression_values[value_placeholder] = value

            update_expression = "SET " + ", ".join(update_parts)

            try:
                result = reports_table.update_item(
                    Key={"report_id": report_id},
                    UpdateExpression=update_expression,
                    ConditionExpression=(
                        "reporter_id = :owner "
                        "AND #status = :pending"
                    ),
                    ExpressionAttributeNames=expression_names,
                    ExpressionAttributeValues=expression_values,
                    ReturnValues="ALL_NEW",
                )

            except ClientError as exc:
                error_code = exc.response["Error"]["Code"]

                if error_code == "ConditionalCheckFailedException":
                    return response(409, {
                        "success": False,
                        "message": (
                            "Report ownership or status changed. "
                            "Update rejected."
                        ),
                    })

                print(f"[ERROR] Update report: {exc}", flush=True)

                return response(500, {
                    "success": False,
                    "message": "Failed to update report",
                })

            return response(200, {
                "success": True,
                "message": "Report updated successfully",
                "report": result["Attributes"],
            })

        # UNKNOWN ENDPOINT

        return response(404, {
            "success": False,
            "message": "Endpoint not found",
        })

    except PermissionError as exc:
        return response(403, {
            "success": False,
            "message": str(exc),
        })

    except Exception as exc:
        print(f"[ERROR] ReportsFunction: {exc}", flush=True)

        return response(500, {
            "success": False,
            "message": "Internal server error",
        })
