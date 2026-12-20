
import json
from decimal import Decimal
from uuid import uuid4
from unittest.mock import patch

from backend.auth.token_utils import create_access_token
from backend.database.db_client import dynamodb
from backend.functions.shelter_requests.app import lambda_handler


reports_table = dynamodb.Table("AssistanceReports")
requests_table = dynamodb.Table("ShelterRequests")
inventory_table = dynamodb.Table("Inventory")
deliveries_table = dynamodb.Table("Deliveries")
allocations_table = dynamodb.Table("Allocations")
mappings_table = dynamodb.Table("AllocationDeliveries")

SHELTER_OWNER_ID = "USR-RICH-SHELTER-001"
SHELTER_ID = "SHL-RICH-001"

OTHER_SHELTER_OWNER_ID = "USR-RICH-SHELTER-002"
OTHER_SHELTER_ID = "SHL-RICH-002"

CENTRE_OWNER_ID = "USR-RICH-CENTRE-001"
CENTRE_ID = "CTR-RICH-001"

REPORTER_ID = "USR-RICH-REPORTER-001"

shelter_token = create_access_token(
    SHELTER_OWNER_ID,
    "shelter",
)

other_shelter_token = create_access_token(
    OTHER_SHELTER_OWNER_ID,
    "shelter",
)

centre_token = create_access_token(
    CENTRE_OWNER_ID,
    "collection_centre",
)

reporter_token = create_access_token(
    REPORTER_ID,
    "reporter",
)


def make_event(method, path, body=None, token=shelter_token):
    return {
        "httpMethod": method,
        "path": path,
        "headers": {
            "Authorization": f"Bearer {token}",
        },
        "body": json.dumps(body) if body is not None else None,
    }


def invoke(method, path, body=None, token=shelter_token):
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


def cleanup(
    report_ids,
    request_ids,
    inventory_ids,
    delivery_ids=None,
    allocation_ids=None,
):
    for report_id in report_ids:
        reports_table.delete_item(
            Key={"report_id": report_id}
        )

    for request_id in request_ids:
        requests_table.delete_item(
            Key={"request_id": request_id}
        )

    for inventory_id in inventory_ids:
        inventory_table.delete_item(
            Key={"inventory_id": inventory_id}
        )

    for delivery_id in delivery_ids or []:
        deliveries_table.delete_item(
            Key={"delivery_id": delivery_id}
        )

    for allocation_id in allocation_ids or []:
        mappings_table.delete_item(
            Key={"allocation_id": allocation_id}
        )
        allocations_table.delete_item(
            Key={"allocation_id": allocation_id}
        )


def run_tests():
    suffix = uuid4().hex[:10].upper()

    approved_report_id = f"REP-TEST-{suffix}"
    pending_report_id = f"REP-PENDING-{suffix}"
    inventory_id = f"INV-TEST-{suffix}"

    delivery_id = f"DLV-TEST-{suffix}"
    allocation_id = f"ALC-TEST-{suffix}"
    receipt_request_id = f"REQ-RECEIPT-{suffix}"

    created_report_ids = []
    created_request_ids = []
    created_inventory_ids = []
    created_delivery_ids = []
    created_allocation_ids = []

    try:
        # --------------------------------------------------
        # CREATE TEMPORARY TEST REPORTS
        # --------------------------------------------------

        reports_table.put_item(
            Item={
                "report_id": approved_report_id,
                "reporter_id": REPORTER_ID,
                "category": "clothing",
                "description": "Temporary approved shelter test report",
                "address": "Test Address, New Delhi",
                "latitude": Decimal("28.6139"),
                "longitude": Decimal("77.2090"),
                "urgency": "high",
                "status": "approved",
                "created_at": "2026-12-19T00:00:00Z",
                "status_updated_at": "2026-12-19T00:00:00Z",
            }
        )
        created_report_ids.append(approved_report_id)

        reports_table.put_item(
            Item={
                "report_id": pending_report_id,
                "reporter_id": REPORTER_ID,
                "category": "food",
                "description": "Temporary pending shelter test report",
                "address": "Test Address, New Delhi",
                "latitude": Decimal("28.6139"),
                "longitude": Decimal("77.2090"),
                "urgency": "normal",
                "status": "pending",
                "created_at": "2026-12-19T00:00:00Z",
                "status_updated_at": "2026-12-19T00:00:00Z",
            }
        )
        created_report_ids.append(pending_report_id)

        # --------------------------------------------------
        # APPROVED REPORT LISTING
        # --------------------------------------------------

        result = invoke(
            "GET",
            "/shelter/approved-reports",
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 200,
            "Approved report listing",
        )

        check(
            any(
                report["report_id"] == approved_report_id
                for report in data["reports"]
            ),
            "Approved report appears in listing",
        )

        check(
            not any(
                report["report_id"] == pending_report_id
                for report in data["reports"]
            ),
            "Pending report excluded from listing",
        )

        # --------------------------------------------------
        # CONVERT APPROVED REPORT
        # --------------------------------------------------

        result = invoke(
            "POST",
            "/shelter/requests/from-report",
            {
                "report_id": approved_report_id,
                "item_name": "Thermal Blankets",
                "quantity": 8,
            },
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 201,
            "Approved report conversion",
        )

        first_request = data["request"]
        first_request_id = first_request["request_id"]
        created_request_ids.append(first_request_id)

        check(
            first_request["shelter_id"] == SHELTER_ID,
            "Converted request belongs to authenticated shelter",
        )

        check(
            first_request["source_report_id"] == approved_report_id,
            "Source report linked to converted request",
        )

        check(
            first_request["category"] == "clothing"
            and first_request["urgency"] == "high",
            "Report category and urgency copied",
        )

        check(
            first_request["address"] == "Test Address, New Delhi"
            and first_request["latitude"] == 28.6139
            and first_request["longitude"] == 77.2090,
            "Report location copied",
        )

        check(
            first_request["allocated_quantity"] == 0
            and first_request["fulfilled_quantity"] == 0
            and first_request["status"] == "open",
            "Converted request initialized correctly",
        )

        # --------------------------------------------------
        # DUPLICATE CONVERSION
        # --------------------------------------------------

        result = invoke(
            "POST",
            "/shelter/requests/from-report",
            {
                "report_id": approved_report_id,
                "item_name": "Thermal Blankets",
                "quantity": 8,
            },
        )

        check(
            result["statusCode"] == 409,
            "Duplicate conversion by same shelter rejected",
        )

        # --------------------------------------------------
        # SECOND SHELTER CAN ACCEPT SAME REPORT
        # --------------------------------------------------

        result = invoke(
            "POST",
            "/shelter/requests/from-report",
            {
                "report_id": approved_report_id,
                "item_name": "Thermal Blankets",
                "quantity": 4,
            },
            token=other_shelter_token,
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 201,
            "Different shelter can accept same approved report",
        )

        second_request_id = data["request"]["request_id"]
        created_request_ids.append(second_request_id)

        check(
            data["request"]["shelter_id"] == OTHER_SHELTER_ID,
            "Second converted request belongs to second shelter",
        )

        # --------------------------------------------------
        # PENDING REPORT CONVERSION
        # --------------------------------------------------

        result = invoke(
            "POST",
            "/shelter/requests/from-report",
            {
                "report_id": pending_report_id,
                "item_name": "Food Packages",
                "quantity": 5,
            },
        )

        check(
            result["statusCode"] == 400,
            "Pending report conversion rejected",
        )

        # --------------------------------------------------
        # MISSING REPORT
        # --------------------------------------------------

        result = invoke(
            "POST",
            "/shelter/requests/from-report",
            {
                "report_id": "REP-NONEXISTENT-999",
                "item_name": "Blankets",
                "quantity": 5,
            },
        )

        check(
            result["statusCode"] == 404,
            "Missing source report rejected",
        )

        # --------------------------------------------------
        # INVALID CONVERSION INPUT
        # --------------------------------------------------

        result = invoke(
            "POST",
            "/shelter/requests/from-report",
            {
                "report_id": approved_report_id,
                "item_name": "Blankets",
                "quantity": -5,
            },
            token=other_shelter_token,
        )

        check(
            result["statusCode"] == 400,
            "Invalid conversion quantity rejected",
        )

        # --------------------------------------------------
        # MANUAL REQUEST CREATION
        # --------------------------------------------------

        result = invoke(
            "POST",
            "/shelter/requests",
            {
                "item_name": "Emergency Food Kits",
                "category": "food",
                "quantity": 12,
                "urgency": "critical",
            },
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 201,
            "Manual shelter request creation",
        )

        manual_request_id = data["request"]["request_id"]
        created_request_ids.append(manual_request_id)

        check(
            data["request"]["shelter_id"] == SHELTER_ID,
            "Manual request belongs to authenticated shelter",
        )

        check(
            data["request"]["address"] is not None,
            "Manual request defaults to shelter address",
        )

        # --------------------------------------------------
        # PREVENT SOURCE REPORT INJECTION
        # --------------------------------------------------

        result = invoke(
            "POST",
            "/shelter/requests",
            {
                "item_name": "Blankets",
                "category": "clothing",
                "quantity": 5,
                "source_report_id": approved_report_id,
            },
        )

        check(
            result["statusCode"] == 400,
            "Manual source report injection rejected",
        )

        # --------------------------------------------------
        # INVALID MANUAL REQUEST
        # --------------------------------------------------

        result = invoke(
            "POST",
            "/shelter/requests",
            {
                "item_name": "Blankets",
                "category": "clothing",
                "quantity": 0,
            },
        )

        check(
            result["statusCode"] == 400,
            "Invalid manual request quantity rejected",
        )

        # --------------------------------------------------
        # SHELTER REQUEST LISTING
        # --------------------------------------------------

        result = invoke(
            "GET",
            "/shelter/requests",
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 200,
            "Shelter request listing",
        )

        check(
            any(
                request["request_id"] == first_request_id
                for request in data["requests"]
            ),
            "Converted request appears in shelter listing",
        )

        check(
            any(
                request["request_id"] == manual_request_id
                for request in data["requests"]
            ),
            "Manual request appears in shelter listing",
        )

        # --------------------------------------------------
        # INVENTORY MATCHING
        # --------------------------------------------------

        inventory_table.put_item(
            Item={
                "inventory_id": inventory_id,
                "centre_id": CENTRE_ID,
                "item_name": "Thermal Blankets",
                "category": "clothing",
                "condition": "good",
                "quantity": Decimal("10"),
                "allocated_quantity": Decimal("2"),
                "dispatched_quantity": Decimal("3"),
                "address": "Test Centre, New Delhi",
                "latitude": Decimal("28.6139"),
                "longitude": Decimal("77.2090"),
                "created_at": "2026-12-19T00:00:00Z",
                "updated_at": "2026-12-19T00:00:00Z",
            }
        )
        created_inventory_ids.append(inventory_id)

        result = invoke(
            "GET",
            "/collection-centre/requests/matches",
            token=centre_token,
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 200,
            "Collection centre inventory matching",
        )

        first_match = next(
            (
                match
                for match in data["matches"]
                if match["request"]["request_id"] == first_request_id
            ),
            None,
        )

        check(
            first_match is not None,
            "Converted request appears in inventory matching",
        )

        check(
            first_match["available_quantity"] == 5,
            "Available stock subtracts allocated and dispatched quantities",
        )

        check(
            first_match["requested_quantity"] == 8,
            "Matching uses remaining request demand",
        )

        check(
            first_match["match_status"] == "partial",
            "Partial inventory match calculated correctly",
        )

        # --------------------------------------------------
        # COLLECTION CENTRE REQUEST LISTING
        # --------------------------------------------------

        result = invoke(
            "GET",
            "/collection-centre/requests",
            token=centre_token,
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 200,
            "Collection centre request listing",
        )

        check(
            any(
                request["request_id"] == first_request_id
                for request in data["requests"]
            ),
            "Collection centre can retrieve shelter requests",
        )

        # --------------------------------------------------
        # PREPARE DELIVERY FOR OTP TESTS
        # --------------------------------------------------

        requests_table.put_item(
            Item={
                "request_id": receipt_request_id,
                "shelter_id": SHELTER_ID,
                "item_name": "Receipt Test Blankets",
                "category": "clothing",
                "quantity": Decimal("10"),
                "allocated_quantity": Decimal("10"),
                "fulfilled_quantity": Decimal("0"),
                "urgency": "normal",
                "address": "Test Shelter, New Delhi",
                "latitude": Decimal("28.6139"),
                "longitude": Decimal("77.2090"),
                "status": "open",
                "created_at": "2026-12-19T00:00:00Z",
            }
        )
        created_request_ids.append(receipt_request_id)

        allocations_table.put_item(
            Item={
                "allocation_id": allocation_id,
                "request_id": receipt_request_id,
                "inventory_id": inventory_id,
                "quantity": Decimal("10"),
                "status": "dispatched",
                "created_at": "2026-12-19T00:00:00Z",
                "dispatched_at": "2026-12-19T00:10:00Z",
            }
        )
        created_allocation_ids.append(allocation_id)

        deliveries_table.put_item(
            Item={
                "delivery_id": delivery_id,
                "status": "in_transit",
                "volunteer_id": "USR-TEST-VOLUNTEER",
                "created_at": "2026-12-19T00:00:00Z",
                "updated_at": "2026-12-19T00:10:00Z",
            }
        )
        created_delivery_ids.append(delivery_id)

        mappings_table.put_item(
            Item={
                "allocation_id": allocation_id,
                "delivery_id": delivery_id,
                "created_at": "2026-12-19T00:00:00Z",
            }
        )

        otp_path = (
            f"/shelter/deliveries/{delivery_id}/confirmation-otp"
        )

        # --------------------------------------------------
        # SUCCESSFUL OTP GENERATION
        # --------------------------------------------------

        with patch(
            "backend.functions.shelter_requests.app.generate_confirmation_otp",
            return_value={
                "delivery_id": delivery_id,
                "otp": "123456",
                "expires_in": 300,
            },
        ) as otp_mock:
            result = invoke(
                "POST",
                otp_path,
            )

        data = parse_response(result)

        check(
            result["statusCode"] == 200,
            "Shelter can generate OTP for its in-transit delivery",
        )

        check(
            data["otp"] == "123456"
            and data["expires_in"] == 300,
            "Generated OTP and expiry returned",
        )

        check(
            data["delivery_status"] == "in_transit",
            "OTP response confirms delivery status",
        )

        otp_mock.assert_called_once_with(delivery_id)

        # --------------------------------------------------
        # OTHER SHELTER CANNOT GENERATE OTP
        # --------------------------------------------------

        with patch(
            "backend.functions.shelter_requests.app.generate_confirmation_otp"
        ) as otp_mock:
            result = invoke(
                "POST",
                otp_path,
                token=other_shelter_token,
            )

        check(
            result["statusCode"] == 400,
            "Other shelter cannot generate OTP for this delivery",
        )

        otp_mock.assert_not_called()

        # --------------------------------------------------
        # NON-SHELTER CANNOT GENERATE OTP
        # --------------------------------------------------

        with patch(
            "backend.functions.shelter_requests.app.generate_confirmation_otp"
        ) as otp_mock:
            result = invoke(
                "POST",
                otp_path,
                token=reporter_token,
            )

        check(
            result["statusCode"] == 403,
            "Non-shelter cannot access OTP generation endpoint",
        )

        otp_mock.assert_not_called()

        # --------------------------------------------------
        # COLLECTION CENTRE CANNOT GENERATE OTP
        # --------------------------------------------------

        with patch(
            "backend.functions.shelter_requests.app.generate_confirmation_otp"
        ) as otp_mock:
            result = invoke(
                "POST",
                otp_path,
                token=centre_token,
            )

        check(
            result["statusCode"] == 403,
            "Collection centre cannot access shelter OTP endpoint",
        )

        otp_mock.assert_not_called()

        # --------------------------------------------------
        # DELIVERY IN WRONG STATUS
        # --------------------------------------------------

        deliveries_table.update_item(
            Key={"delivery_id": delivery_id},
            UpdateExpression="SET #status = :status",
            ExpressionAttributeNames={
                "#status": "status",
            },
            ExpressionAttributeValues={
                ":status": "claimed",
            },
        )

        with patch(
            "backend.functions.shelter_requests.app.generate_confirmation_otp"
        ) as otp_mock:
            result = invoke(
                "POST",
                otp_path,
            )

        check(
            result["statusCode"] == 400,
            "OTP generation rejected for delivery not in transit",
        )

        otp_mock.assert_not_called()

        # --------------------------------------------------
        # INVALID DELIVERY ID
        # --------------------------------------------------

        with patch(
            "backend.functions.shelter_requests.app.generate_confirmation_otp"
        ) as otp_mock:
            result = invoke(
                "POST",
                "/shelter/deliveries/DLV-NONEXISTENT/confirmation-otp",
            )

        check(
            result["statusCode"] == 400,
            "OTP generation rejected for nonexistent delivery",
        )

        otp_mock.assert_not_called()

        # --------------------------------------------------
        # AUTHORIZATION
        # --------------------------------------------------

        result = invoke(
            "GET",
            "/shelter/requests",
            token=reporter_token,
        )

        check(
            result["statusCode"] == 403,
            "Non-shelter access to shelter endpoint denied",
        )

        result = invoke(
            "GET",
            "/collection-centre/requests",
            token=shelter_token,
        )

        check(
            result["statusCode"] == 403,
            "Non-collection-centre access denied",
        )

        # --------------------------------------------------
        # AUTHENTICATION
        # --------------------------------------------------

        result = invoke(
            "GET",
            "/shelter/requests",
            token="invalid.token.value",
        )

        check(
            result["statusCode"] == 403,
            "Invalid token rejected",
        )

        result = lambda_handler(
            {
                "httpMethod": "GET",
                "path": "/shelter/requests",
                "headers": {},
                "body": None,
            },
            None,
        )

        check(
            result["statusCode"] == 403,
            "Missing authorization rejected",
        )

        print("\nAll Shelter Requests integration tests passed.")

    finally:
        cleanup(
            created_report_ids,
            created_request_ids,
            created_inventory_ids,
            created_delivery_ids,
            created_allocation_ids,
        )
        print("Temporary shelter test records cleaned up.")


if __name__ == "__main__":
    run_tests()
