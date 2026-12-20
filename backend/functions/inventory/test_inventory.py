
import json
from uuid import uuid4

from backend.auth.token_utils import create_access_token
from backend.database.db_client import dynamodb
from backend.database.repositories import get_collection_centres_by_owner
from backend.functions.inventory.app import lambda_handler


inventory_table = dynamodb.Table("Inventory")

CENTRE_OWNER_ID = "USR-RICH-CENTRE-001"
OTHER_CENTRE_OWNER_ID = "USR-RICH-CENTRE-002"
REPORTER_ID = "USR-RICH-REPORTER-001"

centre_token = create_access_token(
    CENTRE_OWNER_ID,
    "collection_centre",
)

other_centre_token = create_access_token(
    OTHER_CENTRE_OWNER_ID,
    "collection_centre",
)

reporter_token = create_access_token(
    REPORTER_ID,
    "reporter",
)


def make_event(method, body=None, token=centre_token):
    return {
        "httpMethod": method,
        "path": "/collection-centre/inventory",
        "headers": {
            "Authorization": f"Bearer {token}",
        },
        "body": json.dumps(body) if body is not None else None,
    }


def invoke(method, body=None, token=centre_token):
    return lambda_handler(
        make_event(method, body, token),
        None,
    )


def parse_response(result):
    return json.loads(result["body"])


def check(condition, message):
    if not condition:
        raise AssertionError(message)

    print(f"{message}: PASS")


def cleanup(inventory_ids):
    for inventory_id in inventory_ids:
        inventory_table.delete_item(
            Key={"inventory_id": inventory_id}
        )


def run_tests():
    suffix = uuid4().hex[:10].upper()
    created_ids = []

    centres = get_collection_centres_by_owner(CENTRE_OWNER_ID)

    if len(centres) != 1:
        raise RuntimeError(
            "Expected exactly one seeded collection centre"
        )

    centre = centres[0]

    try:
        # --------------------------------------------------
        # CREATE INVENTORY
        # --------------------------------------------------

        result = invoke(
            "POST",
            {
                "item_name": "Integration Test Rice",
                "category": "food",
                "condition": "Good",
                "quantity": 12,
            },
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 201,
            "Inventory creation",
        )

        item = data["inventory"]
        inventory_id = item["inventory_id"]
        created_ids.append(inventory_id)

        check(
            item["centre_id"] == centre["centre_id"],
            "Centre identity assigned from authentication",
        )

        check(
            item["address"] == centre["address"]
            and item["latitude"] == float(centre["latitude"])
            and item["longitude"] == float(centre["longitude"]),
            "Inventory inherits collection centre location",
        )

        check(
            isinstance(item["latitude"], (int, float))
            and isinstance(item["longitude"], (int, float)),
            "Coordinates returned as JSON numbers",
        )

        check(
            item["quantity"] == 12
            and item["allocated_quantity"] == 0
            and item["dispatched_quantity"] == 0,
            "Inventory quantities initialized correctly",
        )

        check(
            item["condition"] == "good"
            and item["available_quantity"] == 12
            and item["low_stock"] is False,
            "Inventory condition and derived fields calculated",
        )

        # --------------------------------------------------
        # INVALID INVENTORY QUANTITY
        # --------------------------------------------------

        result = invoke(
            "POST",
            {
                "item_name": "Invalid Test Item",
                "category": "food",
                "condition": "new",
                "quantity": 2.5,
            },
        )

        check(
            result["statusCode"] == 400,
            "Fractional inventory quantity rejected",
        )

        # --------------------------------------------------
        # INVENTORY LISTING
        # --------------------------------------------------

        result = invoke("GET")
        data = parse_response(result)

        check(
            result["statusCode"] == 200,
            "Inventory listing",
        )

        listed_item = next(
            (
                inventory
                for inventory in data["inventory"]
                if inventory["inventory_id"] == inventory_id
            ),
            None,
        )

        check(
            listed_item is not None,
            "Created inventory appears in centre listing",
        )

        check(
            listed_item["available_quantity"] == 12
            and listed_item["low_stock"] is False,
            "Inventory listing calculates available stock",
        )

        # --------------------------------------------------
        # PREPARE ALLOCATED AND DISPATCHED STOCK
        # --------------------------------------------------

        inventory_table.update_item(
            Key={"inventory_id": inventory_id},
            UpdateExpression=(
                "SET allocated_quantity = :allocated, "
                "dispatched_quantity = :dispatched"
            ),
            ExpressionAttributeValues={
                ":allocated": 4,
                ":dispatched": 2,
            },
        )

        # --------------------------------------------------
        # PREVENT REDUCTION BELOW RESERVED STOCK
        # --------------------------------------------------

        result = invoke(
            "PATCH",
            {
                "inventory_id": inventory_id,
                "adjustment": -7,
            },
        )

        check(
            result["statusCode"] == 409,
            "Quantity reduction below allocated and dispatched stock rejected",
        )

        # --------------------------------------------------
        # VALID INVENTORY ADJUSTMENT
        # --------------------------------------------------

        result = invoke(
            "PATCH",
            {
                "inventory_id": inventory_id,
                "adjustment": -4,
            },
        )

        data = parse_response(result)

        check(
            result["statusCode"] == 200,
            "Valid inventory quantity adjustment",
        )

        updated_item = data["inventory"]

        check(
            updated_item["quantity"] == 8
            and updated_item["allocated_quantity"] == 4
            and updated_item["dispatched_quantity"] == 2,
            "Inventory quantity and reserved stock preserved",
        )

        check(
            updated_item["available_quantity"] == 2,
            "Available quantity calculated after adjustment",
        )

        check(
            updated_item["low_stock"] is True,
            "Low stock status updated correctly",
        )

        # --------------------------------------------------
        # INVALID ADJUSTMENT
        # --------------------------------------------------

        result = invoke(
            "PATCH",
            {
                "inventory_id": inventory_id,
                "adjustment": 1.5,
            },
        )

        check(
            result["statusCode"] == 400,
            "Fractional inventory adjustment rejected",
        )

        result = invoke(
            "PATCH",
            {
                "inventory_id": inventory_id,
                "adjustment": 0,
            },
        )

        check(
            result["statusCode"] == 400,
            "Zero inventory adjustment rejected",
        )

        # --------------------------------------------------
        # INVENTORY OWNERSHIP
        # --------------------------------------------------

        result = invoke(
            "PATCH",
            {
                "inventory_id": inventory_id,
                "adjustment": 2,
            },
            token=other_centre_token,
        )

        check(
            result["statusCode"] == 404,
            "Other collection centre cannot modify inventory",
        )

        # --------------------------------------------------
        # ROLE AUTHORIZATION
        # --------------------------------------------------

        result = invoke(
            "GET",
            token=reporter_token,
        )

        check(
            result["statusCode"] == 403,
            "Non-collection-centre access denied",
        )

        # --------------------------------------------------
        # INVALID TOKEN
        # --------------------------------------------------

        result = invoke(
            "GET",
            token="invalid.token.value",
        )

        check(
            result["statusCode"] == 403,
            "Invalid token rejected",
        )

        # --------------------------------------------------
        # MISSING AUTHORIZATION
        # --------------------------------------------------

        result = lambda_handler(
            {
                "httpMethod": "GET",
                "path": "/collection-centre/inventory",
                "headers": {},
                "body": None,
            },
            None,
        )

        check(
            result["statusCode"] == 403,
            "Missing authorization rejected",
        )

        # --------------------------------------------------
        # METHOD VALIDATION
        # --------------------------------------------------

        result = invoke("DELETE")

        check(
            result["statusCode"] == 405,
            "Unsupported HTTP method rejected",
        )

        print("\nAll Inventory integration tests passed.")

    finally:
        cleanup(created_ids)
        print("Temporary inventory test records cleaned up.")


if __name__ == "__main__":
    run_tests()
