
import json
from decimal import Decimal

from backend.auth.protected import protect_endpoint
from backend.database.repositories import (
    get_delivery,
    get_delivery_allocations,
    get_inventory_item,
    get_shelter_request,
    get_collection_centre,
    get_shelter,
    get_shelter_by_owner,
    get_collection_centres_by_owner,
    list_requests_by_shelter,
    list_inventory_by_centre,
    list_allocations_by_request,
    list_allocations_by_inventory,
    get_allocation_delivery,
    list_all_deliveries,
)
from backend.realtime.location_service import get_delivery_location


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
            "Access-Control-Allow-Methods": "GET,OPTIONS",
        },
        "body": json.dumps(body, default=json_serializer),
    }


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
        inventory = get_inventory_item(allocation["inventory_id"])
        request = get_shelter_request(allocation["request_id"])

        if not inventory or not request:
            continue

        centre = get_collection_centre(inventory["centre_id"])
        shelter = get_shelter(request["shelter_id"])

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


def add_live_location(details, delivery):
    details["live_location"] = None

    if delivery.get("status") == "in_transit":
        try:
            details["live_location"] = get_delivery_location(
                delivery["delivery_id"]
            )
        except Exception as error:
            print(
                f"[DELIVERY] Live location unavailable for "
                f"{delivery.get('delivery_id')}: {error}",
                flush=True,
            )

    return details


def is_complete_delivery(allocations, details):
    return (
        bool(allocations)
        and len(details["allocations"]) == len(allocations)
        and details["source_collection_centre"] is not None
        and details["destination_shelter"] is not None
    )


def get_delivery_ids_for_user(user):
    """
    Collects delivery IDs using existing ownership and allocation
    relationships. No client-supplied organization IDs are trusted.
    """
    role = user.get("role")
    user_id = user.get("user_id")
    delivery_ids = set()

    if role == "admin":
        return {
            delivery["delivery_id"]
            for delivery in list_all_deliveries()
            if delivery.get("delivery_id")
        }

    if role == "volunteer":
        from backend.database.repositories import (
            list_deliveries_by_volunteer,
        )

        return {
            delivery["delivery_id"]
            for delivery in list_deliveries_by_volunteer(user_id)
            if delivery.get("delivery_id")
        }

    if role == "shelter":
        owned_shelters = get_shelter_by_owner(user_id)

        for shelter in owned_shelters:
            shelter_id = shelter.get("shelter_id")
            if not shelter_id:
                continue

            requests = list_requests_by_shelter(shelter_id)

            for request in requests:
                request_id = request.get("request_id")
                if not request_id:
                    continue

                allocations = list_allocations_by_request(request_id)

                for allocation in allocations:
                    mapping = get_allocation_delivery(
                        allocation["allocation_id"]
                    )

                    if mapping and mapping.get("delivery_id"):
                        delivery_ids.add(mapping["delivery_id"])

    elif role == "collection_centre":
        owned_centres = get_collection_centres_by_owner(user_id)

        for centre in owned_centres:
            centre_id = centre.get("centre_id")
            if not centre_id:
                continue

            inventory_items = list_inventory_by_centre(centre_id)

            for inventory in inventory_items:
                inventory_id = inventory.get("inventory_id")
                if not inventory_id:
                    continue

                allocations = list_allocations_by_inventory(inventory_id)

                for allocation in allocations:
                    mapping = get_allocation_delivery(
                        allocation["allocation_id"]
                    )

                    if mapping and mapping.get("delivery_id"):
                        delivery_ids.add(mapping["delivery_id"])

    return delivery_ids


def list_user_deliveries(user):
    """
    Lists deliveries visible to the authenticated role:
    - Admin: all deliveries
    - Volunteer: assigned deliveries
    - Shelter: deliveries linked to owned shelters
    - Collection centre: deliveries linked to owned centres
    """
    try:
        delivery_ids = get_delivery_ids_for_user(user)
        deliveries = []

        for delivery_id in delivery_ids:
            delivery = get_delivery(delivery_id)

            if not delivery:
                continue

            try:
                allocations = get_delivery_allocations(delivery_id)
                details = enrich_delivery(delivery, allocations)

                if not is_complete_delivery(allocations, details):
                    print(
                        f"[DELIVERY] Skipping incomplete delivery: {delivery_id}",
                        flush=True,
                    )
                    continue

                add_live_location(details, delivery)
                deliveries.append(details)

            except ValueError as error:
                print(
                    f"[DELIVERY] Skipping inconsistent delivery "
                    f"{delivery_id}: {error}",
                    flush=True,
                )
                continue

        deliveries.sort(
            key=lambda item: item.get("created_at", ""),
            reverse=True,
        )

        return response(200, {
            "success": True,
            "message": "Deliveries retrieved successfully.",
            "count": len(deliveries),
            "deliveries": deliveries,
        })

    except Exception as error:
        print(
            "[DELIVERY] List deliveries error:",
            str(error),
            flush=True,
        )
        return response(500, {
            "success": False,
            "message": "Failed to retrieve deliveries.",
        })


def view_delivery(delivery_id, user):
    """
    Shared delivery details endpoint.

    Access:
    - Assigned volunteer
    - Owner of the destination shelter
    - Owner of the source collection centre
    - Admin

    Live location is included only while the delivery is in transit.
    """
    try:
        delivery = get_delivery(delivery_id)

        if not delivery:
            return response(404, {
                "success": False,
                "message": "Delivery not found.",
            })

        allocations = get_delivery_allocations(delivery_id)
        details = enrich_delivery(delivery, allocations)

        if not is_complete_delivery(allocations, details):
            return response(409, {
                "success": False,
                "message": "Delivery details could not be fully resolved.",
            })

        role = user.get("role")
        user_id = user.get("user_id")
        authorized = False

        if role == "admin":
            authorized = True

        elif role == "volunteer":
            authorized = delivery.get("volunteer_id") == user_id

        elif role == "shelter":
            owned_shelters = get_shelter_by_owner(user_id)
            destination_id = details["destination_shelter"]["shelter_id"]

            authorized = any(
                shelter.get("shelter_id") == destination_id
                for shelter in owned_shelters
            )

        elif role == "collection_centre":
            owned_centres = get_collection_centres_by_owner(user_id)
            source_id = details["source_collection_centre"]["centre_id"]

            authorized = any(
                centre.get("centre_id") == source_id
                for centre in owned_centres
            )

        if not authorized:
            return response(403, {
                "success": False,
                "message": "You are not authorized to view this delivery.",
            })

        add_live_location(details, delivery)

        return response(200, {
            "success": True,
            "delivery": details,
        })

    except ValueError as error:
        return response(409, {
            "success": False,
            "message": str(error),
        })

    except Exception as error:
        print(
            "[DELIVERY] View delivery error:",
            str(error),
            flush=True,
        )
        return response(500, {
            "success": False,
            "message": "Failed to retrieve delivery details.",
        })


def lambda_handler(event, context):
    path = event.get("path", "").rstrip("/")
    method = event.get("httpMethod", "").upper()

    if method == "OPTIONS":
        return response(200, {"success": True})

    try:
        user = protect_endpoint(
            headers=event.get("headers", {}),
            allowed_roles=[
                "volunteer",
                "shelter",
                "collection_centre",
                "admin",
            ],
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

    path_parts = [part for part in path.split("/") if part]

    if method == "GET" and path_parts == ["deliveries"]:
        return list_user_deliveries(user)

    if (
        method == "GET"
        and len(path_parts) == 2
        and path_parts[0] == "deliveries"
    ):
        delivery_id = path_parts[1].strip()

        if not delivery_id:
            return response(400, {
                "success": False,
                "message": "Delivery ID is required.",
            })

        return view_delivery(delivery_id, user)

    return response(404, {
        "success": False,
        "message": "Endpoint not found.",
    })
