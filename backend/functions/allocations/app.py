
import json
from decimal import Decimal

from boto3.dynamodb.conditions import Attr, Key

from backend.auth.protected import protect_endpoint
from backend.database.db_client import dynamodb
from backend.database.repositories import get_collection_centres_by_owner
from backend.database.operations.allocation_service import create_allocation
from backend.database.operations.delivery_service import (
    create_delivery,
    add_allocations_to_delivery,
)


inventory_table = dynamodb.Table("Inventory")
allocations_table = dynamodb.Table("Allocations")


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


def parse_body(event):
    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        raise ValueError("Invalid JSON request body")

    if not isinstance(body, dict):
        raise ValueError("Request body must be a JSON object")

    return body


def resolve_centre(user_id):
    centres = get_collection_centres_by_owner(user_id)

    if not centres:
        raise LookupError(
            "Collection centre is not assigned to this account"
        )

    if len(centres) > 1:
        raise RuntimeError(
            "Multiple collection centres are assigned to this account"
        )

    return centres[0]["centre_id"]


def parse_quantity(value):
    if isinstance(value, bool):
        raise ValueError("Quantity must be a positive whole number")

    try:
        quantity = int(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("Quantity must be a positive whole number")

    if isinstance(value, float) and not value.is_integer():
        raise ValueError("Quantity must be a positive whole number")

    if isinstance(value, str) and str(quantity) != value.strip():
        raise ValueError("Quantity must be a positive whole number")

    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero")

    return quantity


def get_centre_allocations(centre_id):
    inventory_ids = set()
    inventory_response = inventory_table.query(
        IndexName="CentreInventoryIndex",
        KeyConditionExpression=Key("centre_id").eq(centre_id),
        ProjectionExpression="inventory_id",
    )

    while True:
        for item in inventory_response.get("Items", []):
            inventory_ids.add(item["inventory_id"])

        last_key = inventory_response.get("LastEvaluatedKey")
        if not last_key:
            break

        inventory_response = inventory_table.query(
            IndexName="CentreInventoryIndex",
            KeyConditionExpression=Key("centre_id").eq(centre_id),
            ProjectionExpression="inventory_id",
            ExclusiveStartKey=last_key,
        )

    if not inventory_ids:
        return []

    allocations = []
    scan_response = allocations_table.scan()

    while True:
        for allocation in scan_response.get("Items", []):
            if allocation.get("inventory_id") in inventory_ids:
                allocations.append(allocation)

        last_key = scan_response.get("LastEvaluatedKey")
        if not last_key:
            break

        scan_response = allocations_table.scan(
            ExclusiveStartKey=last_key
        )

    allocations.sort(
        key=lambda item: item.get("created_at", ""),
        reverse=True,
    )

    return allocations


def lambda_handler(event, context):
    path = event.get("path", "").rstrip("/")
    method = event.get("httpMethod", "").upper()

    if method == "OPTIONS":
        return response(200, {"success": True})

    try:
        user = protect_endpoint(
            headers=event.get("headers", {}),
            allowed_roles=["collection_centre"],
        )

        centre_id = resolve_centre(user["user_id"])

    except PermissionError as error:
        return response(403, {
            "success": False,
            "message": str(error),
        })

    except LookupError as error:
        return response(400, {
            "success": False,
            "message": str(error),
        })

    except RuntimeError as error:
        print("[ALLOCATIONS] Centre resolution error:", str(error), flush=True)
        return response(409, {
            "success": False,
            "message": str(error),
        })

    except Exception as error:
        print("[ALLOCATIONS] Authentication error:", str(error), flush=True)
        return response(500, {
            "success": False,
            "message": "Authentication failed",
        })

    # GET /collection-centre/allocations
    # Retrieve allocations associated with this centre's inventory.

    if method == "GET" and path.endswith("/collection-centre/allocations"):
        try:
            allocations = get_centre_allocations(centre_id)

            return response(200, {
                "success": True,
                "allocations": allocations,
            })

        except Exception as error:
            print("[ALLOCATIONS] Fetch error:", str(error), flush=True)
            return response(500, {
                "success": False,
                "message": "Failed to retrieve allocations",
            })

    # POST /collection-centre/allocations
    # Reserve inventory for a shelter request.
    # This does NOT create a delivery.

    if method == "POST" and path.endswith("/collection-centre/allocations"):
        try:
            body = parse_body(event)

            request_id = str(body.get("request_id", "")).strip()
            inventory_id = str(body.get("inventory_id", "")).strip()

            if not request_id or not inventory_id:
                return response(400, {
                    "success": False,
                    "message": "Request ID and inventory ID are required",
                })

            try:
                quantity = parse_quantity(body.get("quantity"))
            except ValueError as error:
                return response(400, {
                    "success": False,
                    "message": str(error),
                })

            allocation = create_allocation(
                request_id=request_id,
                inventory_id=inventory_id,
                centre_id=centre_id,
                quantity=quantity,
            )

            return response(201, {
                "success": True,
                "message": "Inventory allocated successfully",
                "allocation": allocation,
            })

        except ValueError as error:
            return response(409, {
                "success": False,
                "message": str(error),
            })

        except Exception as error:
            print("[ALLOCATIONS] Creation error:", str(error), flush=True)
            return response(500, {
                "success": False,
                "message": "Failed to create allocation",
            })

    # POST /collection-centre/deliveries
    # Create a delivery using one or more existing reserved allocations.

    if method == "POST" and path.endswith("/collection-centre/deliveries"):
        try:
            body = parse_body(event)
            allocation_ids = body.get("allocation_ids")

            if not isinstance(allocation_ids, list) or not allocation_ids:
                return response(400, {
                    "success": False,
                    "message": "At least one allocation ID is required",
                })

            delivery = create_delivery(
                centre_id=centre_id,
                allocation_ids=allocation_ids,
            )

            return response(201, {
                "success": True,
                "message": "Delivery created successfully",
                "delivery": delivery,
            })

        except ValueError as error:
            return response(409, {
                "success": False,
                "message": str(error),
            })

        except Exception as error:
            print("[ALLOCATIONS] Delivery creation error:", str(error), flush=True)
            return response(500, {
                "success": False,
                "message": "Failed to create delivery",
            })

    # PATCH /collection-centre/deliveries/{delivery_id}/allocations
    # Add reserved allocations to an existing available delivery.

    if (
        method == "PATCH"
        and "/collection-centre/deliveries/" in path
        and path.endswith("/allocations")
    ):
        try:
            path_parts = path.split("/")

            if len(path_parts) < 5:
                return response(400, {
                    "success": False,
                    "message": "Delivery ID is required",
                })

            delivery_id = path_parts[-2].strip()

            if not delivery_id:
                return response(400, {
                    "success": False,
                    "message": "Delivery ID is required",
                })

            body = parse_body(event)
            allocation_ids = body.get("allocation_ids")

            if not isinstance(allocation_ids, list) or not allocation_ids:
                return response(400, {
                    "success": False,
                    "message": "At least one allocation ID is required",
                })

            result = add_allocations_to_delivery(
                delivery_id=delivery_id,
                centre_id=centre_id,
                allocation_ids=allocation_ids,
            )

            return response(200, {
                "success": True,
                "message": "Allocations added to delivery successfully",
                "result": result,
            })

        except ValueError as error:
            return response(409, {
                "success": False,
                "message": str(error),
            })

        except Exception as error:
            print("[ALLOCATIONS] Delivery update error:", str(error), flush=True)
            return response(500, {
                "success": False,
                "message": "Failed to update delivery",
            })

    return response(404, {
        "success": False,
        "message": "Endpoint not found",
    })
