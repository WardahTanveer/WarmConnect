
import json
from decimal import Decimal
from uuid import uuid4

from backend.auth.protected import protect_endpoint
from backend.database.repositories import (
    list_available_deliveries,
    list_deliveries_by_volunteer,
    get_delivery,
    get_delivery_allocations,
    get_inventory_item,
    get_shelter_request,
    get_collection_centre,
    get_shelter,
    claim_delivery,
    release_delivery,
    pickup_delivery,
    mark_delivery_in_transit,
    get_delivery_shelter_id,
    confirm_delivery_receipt,
)

from backend.realtime.otp_service import (
    reserve_confirmation_otp,
    consume_confirmation_otp,
    release_confirmation_otp,
)

from backend.realtime.location_service import (
    update_delivery_location,
    delete_delivery_location,
)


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


def parse_body(event):
    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        raise ValueError("Invalid JSON request body")

    if not isinstance(body, dict):
        raise ValueError("Request body must be a JSON object")

    return body


def get_delivery_id(path, action):
    """
    Extracts a delivery ID from:
    /volunteer/deliveries/{delivery_id}/{action}
    """
    parts = [part for part in path.split("/") if part]

    try:
        index = parts.index("deliveries")
    except ValueError:
        return None

    if len(parts) <= index + 2:
        return None

    if parts[index + 2] != action:
        return None

    delivery_id = parts[index + 1].strip()
    return delivery_id or None


def enrich_delivery(delivery, allocations=None):
    """
    Resolves delivery contents and organization details through
    the canonical AllocationDeliveries relationships.
    """
    delivery_id = delivery["delivery_id"]

    if allocations is None:
        allocations = get_delivery_allocations(delivery_id)

    enriched_allocations = []
    source_centre = None
    destination_shelter = None

    for allocation in allocations:
        inventory = get_inventory_item(
            allocation["inventory_id"]
        )

        request = get_shelter_request(
            allocation["request_id"]
        )

        if not inventory or not request:
            continue

        centre = get_collection_centre(
            inventory["centre_id"]
        )

        shelter = get_shelter(
            request["shelter_id"]
        )

        if not centre or not shelter:
            continue

        if source_centre is None:
            source_centre = centre
        elif source_centre["centre_id"] != centre["centre_id"]:
            raise ValueError(
                "Delivery allocations belong to different collection centres."
            )

        if destination_shelter is None:
            destination_shelter = shelter
        elif destination_shelter["shelter_id"] != shelter["shelter_id"]:
            raise ValueError(
                "Delivery allocations belong to different shelters."
            )

        enriched_allocations.append({
            "allocation_id": allocation["allocation_id"],
            "quantity": allocation["quantity"],
            "status": allocation["status"],
            "created_at": allocation["created_at"],
            "inventory": {
                "inventory_id": inventory["inventory_id"],
                "item_name": inventory["item_name"],
                "category": inventory["category"],
                "condition": inventory["condition"],
                "address": inventory["address"],
                "latitude": inventory["latitude"],
                "longitude": inventory["longitude"],
            },
            "request": {
                "request_id": request["request_id"],
                "item_name": request["item_name"],
                "category": request["category"],
                "urgency": request["urgency"],
                "address": request["address"],
                "latitude": request["latitude"],
                "longitude": request["longitude"],
            },
        })

    return {
        **delivery,
        "allocations": enriched_allocations,
        "source_collection_centre": (
            {
                "centre_id": source_centre["centre_id"],
                "name": source_centre["name"],
                "address": source_centre["address"],
                "latitude": source_centre["latitude"],
                "longitude": source_centre["longitude"],
            }
            if source_centre else None
        ),
        "destination_shelter": (
            {
                "shelter_id": destination_shelter["shelter_id"],
                "name": destination_shelter["name"],
                "address": destination_shelter["address"],
                "latitude": destination_shelter["latitude"],
                "longitude": destination_shelter["longitude"],
            }
            if destination_shelter else None
        ),
    }


def enrich_deliveries(deliveries):
    return [
        enrich_delivery(delivery)
        for delivery in deliveries
    ]


def update_location(delivery_id, volunteer_id, event):
    """
    Stores the latest GPS location of the volunteer assigned
    to an in-transit delivery.
    """

    try:
        body = parse_body(event)

    except ValueError as error:
        return response(400, {
            "success": False,
            "message": str(error),
        })

    allowed_fields = {
        "latitude",
        "longitude",
        "accuracy",
    }

    if set(body) - allowed_fields:
        return response(400, {
            "success": False,
            "message": "Unexpected location fields.",
        })

    if "latitude" not in body or "longitude" not in body:
        return response(400, {
            "success": False,
            "message": "Latitude and longitude are required.",
        })

    try:
        delivery = get_delivery(delivery_id)

        if not delivery:
            return response(404, {
                "success": False,
                "message": "Delivery not found.",
            })

        if delivery.get("volunteer_id") != volunteer_id:
            return response(403, {
                "success": False,
                "message": "This delivery is not assigned to you.",
            })

        if delivery.get("status") != "in_transit":
            return response(409, {
                "success": False,
                "message": (
                    "Location updates are only allowed "
                    "while the delivery is in transit."
                ),
            })

        location = update_delivery_location(
            delivery_id=delivery_id,
            latitude=body["latitude"],
            longitude=body["longitude"],
            accuracy=body.get("accuracy"),
        )

        return response(200, {
            "success": True,
            "message": "Location updated successfully.",
            "location": location,
        })

    except ValueError as error:
        return response(400, {
            "success": False,
            "message": str(error),
        })

    except Exception as error:
        print(
            "[VOLUNTEER] Location update error:",
            str(error),
            flush=True,
        )
        return response(500, {
            "success": False,
            "message": "Failed to update delivery location.",
        })


def confirm_receipt(delivery_id, volunteer_id, event):
    """
    Confirms shelter receipt using the OTP supplied by the
    assigned volunteer.
    """

    try:
        body = parse_body(event)
    except ValueError as error:
        return response(400, {
            "success": False,
            "message": str(error),
        })

    otp = body.get("otp")

    if (
        not isinstance(otp, str)
        or len(otp) != 6
        or not otp.isdigit()
    ):
        return response(400, {
            "success": False,
            "message": "A valid six-digit OTP is required.",
        })

    try:
        delivery = get_delivery(delivery_id)

        if not delivery:
            return response(404, {
                "success": False,
                "message": "Delivery not found.",
            })

        if delivery.get("volunteer_id") != volunteer_id:
            return response(403, {
                "success": False,
                "message": "This delivery is not assigned to you.",
            })

        if delivery.get("status") != "in_transit":
            return response(409, {
                "success": False,
                "message": "Delivery must be in transit to confirm receipt.",
            })

    except Exception as error:
        print(
            "[VOLUNTEER] Delivery lookup error:",
            str(error),
            flush=True,
        )
        return response(500, {
            "success": False,
            "message": "Failed to retrieve delivery.",
        })

    reservation_id = str(uuid4())

    try:
        shelter_id = get_delivery_shelter_id(delivery_id)

    except ValueError as error:
        return response(409, {
            "success": False,
            "message": str(error),
        })

    except Exception as error:
        print(
            "[VOLUNTEER] Delivery destination validation error:",
            str(error),
            flush=True,
        )
        return response(500, {
            "success": False,
            "message": "Failed to validate delivery destination.",
        })

    try:
        reserved = reserve_confirmation_otp(
            delivery_id,
            otp,
            reservation_id,
        )

    except Exception as error:
        print(
            "[VOLUNTEER] OTP reservation error:",
            str(error),
            flush=True,
        )
        return response(500, {
            "success": False,
            "message": "OTP verification service is unavailable.",
        })

    if not reserved:
        return response(400, {
            "success": False,
            "message": "Invalid, expired, or already-used OTP.",
        })

    try:
        result = confirm_delivery_receipt(
            delivery_id=delivery_id,
            shelter_id=shelter_id,
        )

    except ValueError as error:
        try:
            release_confirmation_otp(
                delivery_id,
                reservation_id,
            )
        except Exception as release_error:
            print(
                "[VOLUNTEER] OTP release error:",
                str(release_error),
                flush=True,
            )

        return response(409, {
            "success": False,
            "message": str(error),
        })

    except Exception as error:
        try:
            release_confirmation_otp(
                delivery_id,
                reservation_id,
            )
        except Exception as release_error:
            print(
                "[VOLUNTEER] OTP release error:",
                str(release_error),
                flush=True,
            )

        print(
            "[VOLUNTEER] Receipt confirmation error:",
            str(error),
            flush=True,
        )

        return response(500, {
            "success": False,
            "message": "Failed to confirm delivery receipt.",
        })

    try:
        consumed = consume_confirmation_otp(
            delivery_id,
            reservation_id,
        )

        if not consumed:
            print(
                "[VOLUNTEER] Warning: Receipt committed but OTP "
                "consumption was not confirmed.",
                flush=True,
            )

    except Exception as error:
        print(
            "[VOLUNTEER] OTP consumption error after receipt commit:",
            str(error),
            flush=True,
        )

    try:
        delete_delivery_location(delivery_id)

    except Exception as error:
        print(
            "[VOLUNTEER] Location cleanup error after receipt:",
            str(error),
            flush=True,
        )

    return response(200, {
        "success": True,
        "message": "Delivery receipt confirmed successfully.",
        "delivery": result,
    })


def lambda_handler(event, context):
    path = event.get("path", "").rstrip("/")
    method = event.get("httpMethod", "").upper()

    if method == "OPTIONS":
        return response(200, {"success": True})

    try:
        user = protect_endpoint(
            headers=event.get("headers", {}),
            allowed_roles=["volunteer"],
        )

    except PermissionError as error:
        return response(403, {
            "success": False,
            "message": str(error),
        })

    except Exception as error:
        print(
            "[DELIVERY] Authentication error:",
            str(error),
            flush=True,
        )
        return response(500, {
            "success": False,
            "message": "Authentication failed",
        })

    # All remaining endpoints are volunteer-only.

    if user.get("role") != "volunteer":
        return response(403, {
            "success": False,
            "message": "This endpoint is only available to volunteers.",
        })

    volunteer_id = user["user_id"]

    # GET /volunteer/deliveries/available

    if (
        method == "GET"
        and path.endswith("/volunteer/deliveries/available")
    ):
        try:
            deliveries = list_available_deliveries()

            return response(200, {
                "success": True,
                "deliveries": enrich_deliveries(deliveries),
            })

        except Exception as error:
            print(
                "[VOLUNTEER] Available deliveries error:",
                str(error),
                flush=True,
            )
            return response(500, {
                "success": False,
                "message": "Failed to retrieve available deliveries",
            })

    # GET /volunteer/deliveries/mine

    if (
        method == "GET"
        and path.endswith("/volunteer/deliveries/mine")
    ):
        try:
            deliveries = list_deliveries_by_volunteer(volunteer_id)

            return response(200, {
                "success": True,
                "deliveries": enrich_deliveries(deliveries),
            })

        except Exception as error:
            print(
                "[VOLUNTEER] Assigned deliveries error:",
                str(error),
                flush=True,
            )
            return response(500, {
                "success": False,
                "message": "Failed to retrieve assigned deliveries",
            })

    # POST /volunteer/deliveries/{delivery_id}/claim

    if method == "POST" and path.endswith("/claim"):
        delivery_id = get_delivery_id(path, "claim")

        if not delivery_id:
            return response(400, {
                "success": False,
                "message": "Delivery ID is required",
            })

        try:
            delivery = claim_delivery(
                delivery_id=delivery_id,
                volunteer_id=volunteer_id,
            )

            return response(200, {
                "success": True,
                "message": "Delivery claimed successfully",
                "delivery": delivery,
            })

        except ValueError as error:
            return response(409, {
                "success": False,
                "message": str(error),
            })

        except Exception as error:
            print(
                "[VOLUNTEER] Claim error:",
                str(error),
                flush=True,
            )
            return response(500, {
                "success": False,
                "message": "Failed to claim delivery",
            })

    # POST /volunteer/deliveries/{delivery_id}/release

    if method == "POST" and path.endswith("/release"):
        delivery_id = get_delivery_id(path, "release")

        if not delivery_id:
            return response(400, {
                "success": False,
                "message": "Delivery ID is required",
            })

        try:
            delivery = release_delivery(
                delivery_id=delivery_id,
                volunteer_id=volunteer_id,
            )

            try:
                delete_delivery_location(delivery_id)
            except Exception as location_error:
                print(
                    "[VOLUNTEER] Location cleanup error after release:",
                    str(location_error),
                    flush=True,
                )

            return response(200, {
                "success": True,
                "message": "Delivery released successfully",
                "delivery": delivery,
            })

        except ValueError as error:
            return response(409, {
                "success": False,
                "message": str(error),
            })

        except Exception as error:
            print(
                "[VOLUNTEER] Release error:",
                str(error),
                flush=True,
            )
            return response(500, {
                "success": False,
                "message": "Failed to release delivery",
            })

    # POST /volunteer/deliveries/{delivery_id}/status

    if method == "POST" and path.endswith("/status"):
        delivery_id = get_delivery_id(path, "status")

        if not delivery_id:
            return response(400, {
                "success": False,
                "message": "Delivery ID is required",
            })

        try:
            body = parse_body(event)
        except ValueError as error:
            return response(400, {
                "success": False,
                "message": str(error),
            })

        try:
            new_status = body.get("status")

            if new_status == "picked_up":
                result = pickup_delivery(
                    delivery_id=delivery_id,
                    volunteer_id=volunteer_id,
                )

            elif new_status == "in_transit":
                result = mark_delivery_in_transit(
                    delivery_id=delivery_id,
                    volunteer_id=volunteer_id,
                )

            else:
                return response(400, {
                    "success": False,
                    "message": (
                        "Invalid status. Volunteers can only set "
                        "'picked_up' or 'in_transit'."
                    ),
                })

            return response(200, {
                "success": True,
                "message": "Delivery status updated successfully",
                "delivery": result,
            })

        except ValueError as error:
            return response(409, {
                "success": False,
                "message": str(error),
            })

        except Exception as error:
            print(
                "[VOLUNTEER] Status update error:",
                str(error),
                flush=True,
            )
            return response(500, {
                "success": False,
                "message": "Failed to update delivery status",
            })

    # POST /volunteer/deliveries/{delivery_id}/location

    if method == "POST" and path.endswith("/location"):
        delivery_id = get_delivery_id(path, "location")

        if not delivery_id:
            return response(400, {
                "success": False,
                "message": "Delivery ID is required.",
            })

        return update_location(
            delivery_id,
            volunteer_id,
            event,
        )

    # POST /volunteer/deliveries/{delivery_id}/confirm-receipt

    if method == "POST" and path.endswith("/confirm-receipt"):
        delivery_id = get_delivery_id(
            path,
            "confirm-receipt",
        )

        if not delivery_id:
            return response(400, {
                "success": False,
                "message": "Delivery ID is required",
            })

        return confirm_receipt(
            delivery_id,
            volunteer_id,
            event,
        )

    return response(404, {
        "success": False,
        "message": "Endpoint not found",
    })
