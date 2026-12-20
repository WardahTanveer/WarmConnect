
import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from backend.database.db_client import dynamodb
from backend.database.repositories import get_collection_centres_by_owner
from backend.auth.protected import protect_endpoint


inventory_table = dynamodb.Table("Inventory")
LOW_STOCK_THRESHOLD = 5
ALLOWED_CONDITIONS = {"new", "good", "used"}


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
# VALIDATION HELPERS
# --------------------------------------------------

def parse_body(event):
    try:
        body = event.get("body") or "{}"

        if isinstance(body, str):
            body = json.loads(body)

        if not isinstance(body, dict):
            raise ValueError("Request body must be a JSON object")

        return body

    except json.JSONDecodeError:
        raise ValueError("Invalid JSON body")


def parse_coordinate(value, minimum, maximum, label):
    if isinstance(value, bool) or value is None:
        raise ValueError(f"Valid {label.lower()} is required")

    try:
        value = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"Valid {label.lower()} is required")

    if not value.is_finite() or not minimum <= value <= maximum:
        raise ValueError(f"{label} is outside the valid range")

    return value


def parse_positive_integer(value, label="Quantity"):
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{label} must be a positive whole number")

    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{label} must be a positive whole number")

    if not number.is_finite() or number != number.to_integral_value():
        raise ValueError(f"{label} must be a positive whole number")

    number = int(number)

    if number <= 0:
        raise ValueError(f"{label} must be greater than zero")

    return number


def parse_adjustment(value):
    if isinstance(value, bool) or value is None:
        raise ValueError("Adjustment must be a non-zero whole number")

    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Adjustment must be a non-zero whole number")

    if not number.is_finite() or number != number.to_integral_value():
        raise ValueError("Adjustment must be a non-zero whole number")

    number = int(number)

    if number == 0:
        raise ValueError("Adjustment cannot be zero")

    return number


def parse_location(body, fallback=None):
    location_fields = {"address", "latitude", "longitude"}
    supplied_fields = location_fields.intersection(body)

    if supplied_fields and supplied_fields != location_fields:
        raise ValueError(
            "Address, latitude and longitude must be provided together"
        )

    if not supplied_fields:
        if fallback is None:
            return None

        address = fallback.get("address")
        latitude = fallback.get("latitude")
        longitude = fallback.get("longitude")

    else:
        address = body.get("address")
        latitude = body.get("latitude")
        longitude = body.get("longitude")

    if not isinstance(address, str) or not address.strip():
        raise ValueError("A valid stock address is required")

    return {
        "address": address.strip(),
        "latitude": parse_coordinate(
            latitude,
            Decimal("-90"),
            Decimal("90"),
            "Latitude",
        ),
        "longitude": parse_coordinate(
            longitude,
            Decimal("-180"),
            Decimal("180"),
            "Longitude",
        ),
    }


# --------------------------------------------------
# INVENTORY HELPERS
# --------------------------------------------------

def timestamp():
    return datetime.now(timezone.utc).isoformat()


def get_available_quantity(item):
    return (
        int(item.get("quantity", 0))
        - int(item.get("allocated_quantity", 0))
        - int(item.get("dispatched_quantity", 0))
    )


def resolve_collection_centre(user):
    centres = get_collection_centres_by_owner(user["user_id"])

    if not centres:
        raise LookupError("Collection centre not found")

    if len(centres) > 1:
        raise LookupError(
            "Multiple collection centres found for this account"
        )

    return centres[0]


def add_derived_fields(item):
    available = get_available_quantity(item)
    item["available_quantity"] = available
    item["low_stock"] = available <= LOW_STOCK_THRESHOLD
    return item


# --------------------------------------------------
# LAMBDA HANDLER
# --------------------------------------------------

def lambda_handler(event, context):
    try:
        method = event.get("httpMethod", "GET").upper()
        path = event.get("path", "").rstrip("/")

        # CORS PREFLIGHT

        if method == "OPTIONS":
            return response(200, {
                "success": True,
                "message": "CORS preflight successful",
            })

        # AUTHENTICATION

        user = protect_endpoint(
            headers=event.get("headers") or {},
            allowed_roles=["collection_centre"],
        )

        centre = resolve_collection_centre(user)
        centre_id = centre["centre_id"]

        # --------------------------------------------------
        # GET /inventory
        # --------------------------------------------------

        if method == "GET":
            items = []
            last_key = None

            while True:
                query_args = {
                    "IndexName": "CentreInventoryIndex",
                    "KeyConditionExpression": Key("centre_id").eq(centre_id),
                }

                if last_key:
                    query_args["ExclusiveStartKey"] = last_key

                result = inventory_table.query(**query_args)

                items.extend(result.get("Items", []))
                last_key = result.get("LastEvaluatedKey")

                if not last_key:
                    break

            for item in items:
                add_derived_fields(item)

            return response(200, {
                "success": True,
                "message": "Inventory retrieved successfully",
                "count": len(items),
                "inventory": items,
            })

        # --------------------------------------------------
        # POST /inventory
        # ADD INVENTORY
        # --------------------------------------------------

        if method == "POST":
            try:
                body = parse_body(event)

                allowed_fields = {
                    "item_name",
                    "category",
                    "condition",
                    "quantity",
                    "address",
                    "latitude",
                    "longitude",
                }

                unknown_fields = set(body) - allowed_fields

                if unknown_fields:
                    return response(400, {
                        "success": False,
                        "message": "Unknown inventory fields",
                        "fields": sorted(unknown_fields),
                    })

                item_name = body.get("item_name")
                category = body.get("category")
                condition = body.get("condition")

                if not all(
                    isinstance(value, str) and value.strip()
                    for value in (item_name, category, condition)
                ):
                    raise ValueError(
                        "Item name, category and condition are required"
                    )

                item_name = item_name.strip()
                category = category.strip()
                condition = condition.strip().lower()

                if condition not in ALLOWED_CONDITIONS:
                    raise ValueError(
                        "Condition must be new, good or used"
                    )

                quantity = parse_positive_integer(body.get("quantity"))

                location = parse_location(body, fallback=centre)

                now = timestamp()

                inventory_item = {
                    "inventory_id": f"INV-{uuid4().hex[:12].upper()}",
                    "centre_id": centre_id,
                    "item_name": item_name,
                    "category": category,
                    "condition": condition,
                    "quantity": quantity,
                    "allocated_quantity": 0,
                    "dispatched_quantity": 0,
                    **location,
                    "created_at": now,
                    "updated_at": now,
                }

                inventory_table.put_item(
                    Item=inventory_item,
                    ConditionExpression="attribute_not_exists(inventory_id)",
                )

                add_derived_fields(inventory_item)

                return response(201, {
                    "success": True,
                    "message": "Inventory added successfully",
                    "inventory": inventory_item,
                })

            except ValueError as error:
                return response(400, {
                    "success": False,
                    "message": str(error),
                })

        # --------------------------------------------------
        # PATCH /inventory
        # ADJUST QUANTITY AND/OR UPDATE STOCK LOCATION
        # --------------------------------------------------

        if method == "PATCH":
            try:
                body = parse_body(event)

                allowed_fields = {
                    "inventory_id",
                    "adjustment",
                    "address",
                    "latitude",
                    "longitude",
                }

                unknown_fields = set(body) - allowed_fields

                if unknown_fields:
                    return response(400, {
                        "success": False,
                        "message": "Unknown inventory fields",
                        "fields": sorted(unknown_fields),
                    })

                inventory_id = body.get("inventory_id")

                if (
                    not isinstance(inventory_id, str)
                    or not inventory_id.strip()
                ):
                    raise ValueError("Inventory ID is required")

                inventory_id = inventory_id.strip()

                has_adjustment = "adjustment" in body
                has_location = any(
                    field in body
                    for field in ("address", "latitude", "longitude")
                )

                if not has_adjustment and not has_location:
                    raise ValueError(
                        "Provide a quantity adjustment or stock location"
                    )

                adjustment = None

                if has_adjustment:
                    adjustment = parse_adjustment(body.get("adjustment"))

                location = None

                if has_location:
                    location = parse_location(body)

                result = inventory_table.get_item(
                    Key={"inventory_id": inventory_id},
                    ConsistentRead=True,
                )

                item = result.get("Item")

                if not item or item.get("centre_id") != centre_id:
                    return response(404, {
                        "success": False,
                        "message": "Inventory item not found",
                    })

                now = timestamp()

                update_parts = [
                    "#updated_at = :updated_at",
                ]

                expression_names = {
                    "#updated_at": "updated_at",
                }

                expression_values = {
                    ":updated_at": now,
                    ":centre_id": centre_id,
                }

                condition_parts = [
                    "centre_id = :centre_id",
                ]

                if has_adjustment:
                    quantity = int(item["quantity"])
                    allocated = int(item["allocated_quantity"])
                    dispatched = int(item["dispatched_quantity"])

                    minimum_quantity = allocated + dispatched - adjustment

                    if quantity + adjustment < allocated + dispatched:
                        return response(409, {
                            "success": False,
                            "message": (
                                "Quantity cannot be reduced below allocated "
                                "and dispatched stock"
                            ),
                        })

                    update_parts.append(
                        "#quantity = #quantity + :adjustment"
                    )

                    expression_names["#quantity"] = "quantity"

                    expression_values.update({
                        ":adjustment": adjustment,
                        ":old_quantity": quantity,
                        ":allocated": allocated,
                        ":dispatched": dispatched,
                        ":minimum_quantity": minimum_quantity,
                    })

                    condition_parts.extend([
                        "#quantity = :old_quantity",
                        "allocated_quantity = :allocated",
                        "dispatched_quantity = :dispatched",
                        "#quantity >= :minimum_quantity",
                    ])

                if has_location:
                    for field, value in location.items():
                        name_placeholder = f"#{field}"
                        value_placeholder = f":{field}"

                        expression_names[name_placeholder] = field
                        expression_values[value_placeholder] = value

                        update_parts.append(
                            f"{name_placeholder} = {value_placeholder}"
                        )

                update_result = inventory_table.update_item(
                    Key={"inventory_id": inventory_id},
                    UpdateExpression="SET " + ", ".join(update_parts),
                    ConditionExpression=" AND ".join(condition_parts),
                    ExpressionAttributeNames=expression_names,
                    ExpressionAttributeValues=expression_values,
                    ReturnValues="ALL_NEW",
                )

                updated = update_result["Attributes"]
                add_derived_fields(updated)

                return response(200, {
                    "success": True,
                    "message": "Inventory updated successfully",
                    "inventory": updated,
                })

            except ValueError as error:
                return response(400, {
                    "success": False,
                    "message": str(error),
                })

            except ClientError as error:
                if error.response.get("Error", {}).get("Code") == (
                    "ConditionalCheckFailedException"
                ):
                    return response(409, {
                        "success": False,
                        "message": (
                            "Inventory changed concurrently. "
                            "Refresh and try again."
                        ),
                    })

                print(
                    "[INVENTORY] Update error:",
                    str(error),
                    flush=True,
                )

                return response(500, {
                    "success": False,
                    "message": "Failed to update inventory",
                })

        return response(405, {
            "success": False,
            "message": "Method not allowed",
        })

    except PermissionError as error:
        return response(403, {
            "success": False,
            "message": str(error),
        })

    except LookupError as error:
        message = str(error)

        status_code = 409 if message.startswith("Multiple") else 404

        return response(status_code, {
            "success": False,
            "message": message,
        })

    except Exception as error:
        print(
            "[ERROR] InventoryFunction:",
            str(error),
            flush=True,
        )

        return response(500, {
            "success": False,
            "message": "Internal server error",
        })
