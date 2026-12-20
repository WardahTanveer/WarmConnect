
import json
import re
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from backend.database.db_client import dynamodb
from backend.database.repositories import (
    get_shelter_by_owner,
    get_collection_centres_by_owner,
    get_assistance_report,
    list_reports_by_status,
    create_shelter_request,
    list_requests_by_shelter,
    list_requests_by_status,
    list_inventory_by_centre,
    validate_delivery_for_shelter,
)
from backend.auth.protected import protect_endpoint
from backend.realtime.otp_service import generate_confirmation_otp


requests_table = dynamodb.Table("ShelterRequests")

ALLOWED_URGENCY = {
    "low",
    "normal",
    "medium",
    "high",
    "critical",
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
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        },
        "body": json.dumps(body, default=json_serializer),
    }


# --------------------------------------------------
# VALIDATION HELPERS
# --------------------------------------------------

def parse_body(event):
    try:
        body = json.loads(event.get("body") or "{}")
    except (json.JSONDecodeError, TypeError):
        raise ValueError("Invalid JSON request body")

    if not isinstance(body, dict):
        raise ValueError("Request body must be a JSON object")

    return body


def parse_quantity(value):
    if isinstance(value, bool):
        raise ValueError("Quantity must be a positive integer")

    try:
        quantity = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Quantity must be a positive integer")

    if (
        not quantity.is_finite()
        or quantity <= 0
        or quantity != quantity.to_integral_value()
    ):
        raise ValueError("Quantity must be a positive integer")

    return quantity


def parse_coordinate(value, field, minimum, maximum):
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{field} must be a valid number")

    try:
        coordinate = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{field} must be a valid number")

    if not coordinate.is_finite():
        raise ValueError(f"{field} must be a finite number")

    if coordinate < minimum or coordinate > maximum:
        raise ValueError(f"{field} is outside the valid range")

    return coordinate


def resolve_destination(body, shelter):
    location_fields = {"address", "latitude", "longitude"}
    supplied_fields = location_fields.intersection(body)

    if supplied_fields and supplied_fields != location_fields:
        raise ValueError(
            "Address, latitude and longitude must be provided together"
        )

    if not supplied_fields:
        address = shelter.get("address")
        latitude = shelter.get("latitude")
        longitude = shelter.get("longitude")
    else:
        address = body.get("address")
        latitude = body.get("latitude")
        longitude = body.get("longitude")

    if not isinstance(address, str) or not address.strip():
        raise ValueError("A valid destination address is required")

    return {
        "address": address.strip(),
        "latitude": parse_coordinate(
            latitude,
            "Latitude",
            Decimal("-90"),
            Decimal("90"),
        ),
        "longitude": parse_coordinate(
            longitude,
            "Longitude",
            Decimal("-180"),
            Decimal("180"),
        ),
    }


def remaining_demand(shelter_request):
    quantity = Decimal(str(shelter_request.get("quantity", 0)))
    allocated = Decimal(str(shelter_request.get("allocated_quantity", 0)))
    fulfilled = Decimal(str(shelter_request.get("fulfilled_quantity", 0)))

    return max(Decimal("0"), quantity - allocated - fulfilled)


def available_stock(inventory_item):
    quantity = Decimal(str(inventory_item.get("quantity", 0)))
    allocated = Decimal(str(inventory_item.get("allocated_quantity", 0)))
    dispatched = Decimal(str(inventory_item.get("dispatched_quantity", 0)))

    return max(Decimal("0"), quantity - allocated - dispatched)


# --------------------------------------------------
# BUSINESS RECORD LOOKUP
# --------------------------------------------------

def resolve_shelter(user):
    shelters = get_shelter_by_owner(user["user_id"])

    if not shelters:
        raise LookupError("No shelter is assigned to this account")

    if len(shelters) > 1:
        raise LookupError("Multiple shelters are assigned to this account")

    return shelters[0]


def resolve_collection_centre(user):
    centres = get_collection_centres_by_owner(user["user_id"])

    if not centres:
        raise LookupError(
            "No collection centre is assigned to this account"
        )

    if len(centres) > 1:
        raise LookupError(
            "Multiple collection centres are assigned to this account"
        )

    return centres[0]


# --------------------------------------------------
# LAMBDA HANDLER
# --------------------------------------------------

def lambda_handler(event, context):
    otpSecret = __import__("os").getenv("WARMCONNECT_OTP_SECRET")
    try:
        path = event.get("path", "").rstrip("/")
        method = event.get("httpMethod", "").upper()

        # CORS PREFLIGHT

        if method == "OPTIONS":
            return response(200, {
                "success": True,
                "message": "CORS preflight successful",
            })

        # AUTHENTICATION AND BUSINESS RECORD RESOLUTION

        shelter_routes = (
            path.endswith("/shelter/requests")
            or path.endswith("/shelter/requests/from-report")
            or path.endswith("/shelter/approved-reports")
            or re.search(
                r"/shelter/deliveries/[^/]+/confirmation-otp$",
                path,
            ) is not None
        )

        collection_routes = (
            path.endswith("/collection-centre/requests")
            or path.endswith("/collection-centre/requests/matches")
        )

        if shelter_routes:
            user = protect_endpoint(
                headers=event.get("headers") or {},
                allowed_roles=["shelter"],
            )
            shelter = resolve_shelter(user)
            shelter_id = shelter["shelter_id"]

        elif collection_routes:
            user = protect_endpoint(
                headers=event.get("headers") or {},
                allowed_roles=["collection_centre"],
            )
            centre = resolve_collection_centre(user)
            centre_id = centre["centre_id"]

        else:
            return response(404, {
                "success": False,
                "message": "Endpoint not found",
            })

        # --------------------------------------------------
        # POST /shelter/deliveries/{delivery_id}/confirmation-otp
        # --------------------------------------------------

        otp_match = re.search(
            r"/shelter/deliveries/([^/]+)/confirmation-otp$",
            path,
        )

        if method == "POST" and otp_match:
            delivery_id = otp_match.group(1)

            if not delivery_id.strip():
                raise ValueError("Delivery ID is required")

            delivery = validate_delivery_for_shelter(
                delivery_id,
                shelter_id,
            )

            otp_data = generate_confirmation_otp(delivery_id)

            return response(200, {
                "success": True,
                "message": "Delivery confirmation OTP generated successfully",
                "delivery_id": delivery_id,
                "otp": otp_data["otp"],
                "expires_in": otp_data["expires_in"],
                "delivery_status": delivery["status"],
            })

        # --------------------------------------------------
        # GET /shelter/approved-reports
        # --------------------------------------------------

        if (
            method == "GET"
            and path.endswith("/shelter/approved-reports")
        ):
            reports = list_reports_by_status("approved")

            return response(200, {
                "success": True,
                "message": "Approved reports retrieved successfully",
                "count": len(reports),
                "reports": reports,
            })

        # --------------------------------------------------
        # POST /shelter/requests/from-report
        # --------------------------------------------------

        if (
            method == "POST"
            and path.endswith("/shelter/requests/from-report")
        ):
            try:
                body = parse_body(event)

                allowed_fields = {
                    "report_id",
                    "item_name",
                    "quantity",
                }

                unknown_fields = set(body) - allowed_fields

                if unknown_fields:
                    return response(400, {
                        "success": False,
                        "message": "Unknown request fields",
                        "fields": sorted(unknown_fields),
                    })

                report_id = body.get("report_id")
                item_name = body.get("item_name")

                if (
                    not isinstance(report_id, str)
                    or not report_id.strip()
                ):
                    raise ValueError("Report ID is required")

                if (
                    not isinstance(item_name, str)
                    or not item_name.strip()
                ):
                    raise ValueError("Item name is required")

                report_id = report_id.strip()
                quantity = parse_quantity(body.get("quantity"))

                report = get_assistance_report(report_id)

                if not report:
                    raise LookupError("Assistance report not found")

                if report.get("status") != "approved":
                    raise ValueError(
                        "Only approved reports can be converted into requests"
                    )

                existing_requests = list_requests_by_shelter(shelter_id)

                already_converted = any(
                    request.get("source_report_id") == report_id
                    for request in existing_requests
                )

                if already_converted:
                    return response(409, {
                        "success": False,
                        "message": (
                            "This report has already been converted "
                            "into a request by your shelter"
                        ),
                    })

                category = report.get("category")
                urgency = str(
                    report.get("urgency", "normal")
                ).strip().lower()

                if not isinstance(category, str) or not category.strip():
                    raise ValueError(
                        "The approved report has no valid category"
                    )

                if urgency not in ALLOWED_URGENCY:
                    raise ValueError(
                        "The approved report has an invalid urgency level"
                    )

                address = report.get("address")

                if not isinstance(address, str) or not address.strip():
                    raise ValueError(
                        "The approved report has no valid address"
                    )

                latitude = parse_coordinate(
                    report.get("latitude"),
                    "Latitude",
                    Decimal("-90"),
                    Decimal("90"),
                )

                longitude = parse_coordinate(
                    report.get("longitude"),
                    "Longitude",
                    Decimal("-180"),
                    Decimal("180"),
                )

                request_item = {
                    "request_id": f"REQ-{uuid4().hex[:12].upper()}",
                    "shelter_id": shelter_id,
                    "item_name": item_name.strip(),
                    "category": category.strip(),
                    "quantity": quantity,
                    "allocated_quantity": Decimal("0"),
                    "fulfilled_quantity": Decimal("0"),
                    "urgency": urgency,
                    "address": address.strip(),
                    "latitude": latitude,
                    "longitude": longitude,
                    "status": "open",
                    "source_report_id": report_id,
                }

                saved_request = create_shelter_request(request_item)

                return response(201, {
                    "success": True,
                    "message": (
                        "Approved report converted into a shelter "
                        "request successfully"
                    ),
                    "request": saved_request,
                })

            except ValueError as exc:
                return response(400, {
                    "success": False,
                    "message": str(exc),
                })

        # --------------------------------------------------
        # POST /shelter/requests
        # --------------------------------------------------

        if (
            method == "POST"
            and path.endswith("/shelter/requests")
        ):
            try:
                body = parse_body(event)

                allowed_fields = {
                    "item_name",
                    "category",
                    "quantity",
                    "urgency",
                    "address",
                    "latitude",
                    "longitude",
                }

                unknown_fields = set(body) - allowed_fields

                if unknown_fields:
                    return response(400, {
                        "success": False,
                        "message": "Unknown request fields",
                        "fields": sorted(unknown_fields),
                    })

                item_name = body.get("item_name")
                category = body.get("category")
                urgency = str(
                    body.get("urgency", "normal")
                ).strip().lower()

                if (
                    not isinstance(item_name, str)
                    or not item_name.strip()
                ):
                    raise ValueError("Item name is required")

                if (
                    not isinstance(category, str)
                    or not category.strip()
                ):
                    raise ValueError("Category is required")

                quantity = parse_quantity(body.get("quantity"))

                if urgency not in ALLOWED_URGENCY:
                    raise ValueError("Invalid urgency level")

                destination = resolve_destination(body, shelter)

                request_item = {
                    "request_id": f"REQ-{uuid4().hex[:12].upper()}",
                    "shelter_id": shelter_id,
                    "item_name": item_name.strip(),
                    "category": category.strip(),
                    "quantity": quantity,
                    "allocated_quantity": Decimal("0"),
                    "fulfilled_quantity": Decimal("0"),
                    "urgency": urgency,
                    **destination,
                    "status": "open",
                }

                saved_request = create_shelter_request(request_item)

                return response(201, {
                    "success": True,
                    "message": "Shelter request created successfully",
                    "request": saved_request,
                })

            except ValueError as exc:
                return response(400, {
                    "success": False,
                    "message": str(exc),
                })

        # --------------------------------------------------
        # GET /shelter/requests
        # --------------------------------------------------

        if (
            method == "GET"
            and path.endswith("/shelter/requests")
        ):
            requests = list_requests_by_shelter(shelter_id)

            return response(200, {
                "success": True,
                "message": "Shelter requests retrieved successfully",
                "count": len(requests),
                "requests": requests,
            })

        # --------------------------------------------------
        # GET /collection-centre/requests
        # --------------------------------------------------

        if (
            method == "GET"
            and path.endswith("/collection-centre/requests")
        ):
            requests = []
            scan_kwargs = {}

            while True:
                result = requests_table.scan(**scan_kwargs)
                requests.extend(result.get("Items", []))

                last_key = result.get("LastEvaluatedKey")

                if not last_key:
                    break

                scan_kwargs["ExclusiveStartKey"] = last_key

            return response(200, {
                "success": True,
                "message": "Shelter requests retrieved successfully",
                "count": len(requests),
                "requests": requests,
            })

        # --------------------------------------------------
        # GET /collection-centre/requests/matches
        # --------------------------------------------------

        if (
            method == "GET"
            and path.endswith("/collection-centre/requests/matches")
        ):
            open_requests = list_requests_by_status("open")
            inventory_items = list_inventory_by_centre(centre_id)

            matches = []

            for shelter_request in open_requests:
                demand = remaining_demand(shelter_request)

                if demand <= 0:
                    continue

                requested_name = (
                    shelter_request.get("item_name", "").strip().lower()
                )
                requested_category = (
                    shelter_request.get("category", "").strip().lower()
                )

                available_quantity = Decimal("0")

                for inventory_item in inventory_items:
                    inventory_name = (
                        inventory_item.get("item_name", "").strip().lower()
                    )
                    inventory_category = (
                        inventory_item.get("category", "").strip().lower()
                    )

                    if (
                        requested_name == inventory_name
                        and requested_category == inventory_category
                    ):
                        available_quantity += available_stock(
                            inventory_item
                        )

                if available_quantity >= demand:
                    match_status = "full"
                elif available_quantity > 0:
                    match_status = "partial"
                else:
                    match_status = "unavailable"

                matches.append({
                    "request": shelter_request,
                    "available_quantity": available_quantity,
                    "requested_quantity": demand,
                    "match_status": match_status,
                })

            return response(200, {
                "success": True,
                "message": "Smart matching completed successfully",
                "count": len(matches),
                "matches": matches,
            })

        return response(404, {
            "success": False,
            "message": "Endpoint not found",
        })

    # --------------------------------------------------
    # ERROR HANDLING
    # --------------------------------------------------

    except PermissionError as exc:
        return response(403, {
            "success": False,
            "message": str(exc),
        })

    except LookupError as exc:
        return response(404, {
            "success": False,
            "message": str(exc),
        })

    except ValueError as exc:
        return response(400, {
            "success": False,
            "message": str(exc),
        })

    except Exception as exc:
        print(
            f"[ERROR] ShelterRequestsFunction: {exc}",
            flush=True,
        )

        return response(500, {
            "success": False,
            "message": "Internal server error",
        })
