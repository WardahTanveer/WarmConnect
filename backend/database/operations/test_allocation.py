
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from backend.database.db_client import dynamodb
from backend.database.operations.allocation_service import create_allocation


inventory_table = dynamodb.Table("Inventory")
requests_table = dynamodb.Table("ShelterRequests")
allocations_table = dynamodb.Table("Allocations")


def make_test_records(stock_quantity, request_quantity):
    suffix = uuid4().hex[:10].upper()
    now = datetime.now(timezone.utc).isoformat()

    centre_id = f"CTR-TEST-{suffix}"
    inventory_id = f"INV-TEST-{suffix}"
    request_id = f"REQ-TEST-{suffix}"

    inventory = {
        "inventory_id": inventory_id,
        "centre_id": centre_id,
        "item_name": "Test Rice",
        "category": "food",
        "condition": "good",
        "quantity": Decimal(str(stock_quantity)),
        "allocated_quantity": Decimal("0"),
        "dispatched_quantity": Decimal("0"),
        "address": "Test Address",
        "latitude": Decimal("28.6"),
        "longitude": Decimal("77.2"),
        "created_at": now,
        "updated_at": now,
    }

    request = {
        "request_id": request_id,
        "shelter_id": f"SHL-TEST-{suffix}",
        "item_name": "Rice",
        "category": "food",
        "quantity": Decimal(str(request_quantity)),
        "allocated_quantity": Decimal("0"),
        "fulfilled_quantity": Decimal("0"),
        "urgency": "high",
        "address": "Test Shelter Address",
        "latitude": Decimal("28.6"),
        "longitude": Decimal("77.2"),
        "status": "open",
        "created_at": now,
    }

    inventory_table.put_item(Item=inventory)
    requests_table.put_item(Item=request)

    return inventory, request


def expect_value_error(function, expected_message):
    try:
        function()
    except ValueError as error:
        assert expected_message in str(error), str(error)
    else:
        raise AssertionError("Expected ValueError was not raised")


def cleanup(inventory, request, allocation_id=None):
    inventory_table.delete_item(
        Key={"inventory_id": inventory["inventory_id"]}
    )

    requests_table.delete_item(
        Key={"request_id": request["request_id"]}
    )

    if allocation_id:
        allocations_table.delete_item(
            Key={"allocation_id": allocation_id}
        )


def test_successful_allocation():
    inventory, request = make_test_records(100, 50)
    allocation_id = None

    try:
        allocation = create_allocation(
            request_id=request["request_id"],
            inventory_id=inventory["inventory_id"],
            centre_id=inventory["centre_id"],
            quantity=15,
        )

        allocation_id = allocation["allocation_id"]

        inventory_after = inventory_table.get_item(
            Key={"inventory_id": inventory["inventory_id"]}
        )["Item"]

        request_after = requests_table.get_item(
            Key={"request_id": request["request_id"]}
        )["Item"]

        saved_allocation = allocations_table.get_item(
            Key={"allocation_id": allocation_id}
        )["Item"]

        assert inventory_after["quantity"] == Decimal("100")
        assert inventory_after["allocated_quantity"] == Decimal("15")
        assert inventory_after["dispatched_quantity"] == Decimal("0")

        assert request_after["quantity"] == Decimal("50")
        assert request_after["allocated_quantity"] == Decimal("15")
        assert request_after["fulfilled_quantity"] == Decimal("0")

        assert saved_allocation["status"] == "reserved"
        assert saved_allocation["quantity"] == Decimal("15")
        assert saved_allocation["request_id"] == request["request_id"]
        assert saved_allocation["inventory_id"] == inventory["inventory_id"]

        assert "centre_id" not in saved_allocation
        assert "item_name" not in saved_allocation

        print("Successful allocation: PASS")

    finally:
        cleanup(inventory, request, allocation_id)


def test_insufficient_inventory():
    inventory, request = make_test_records(3, 10)

    try:
        expect_value_error(
            lambda: create_allocation(
                request["request_id"],
                inventory["inventory_id"],
                inventory["centre_id"],
                5,
            ),
            "Insufficient available stock",
        )

        print("Insufficient inventory: PASS")

    finally:
        cleanup(inventory, request)


def test_request_quantity_limit():
    inventory, request = make_test_records(100, 3)

    try:
        expect_value_error(
            lambda: create_allocation(
                request["request_id"],
                inventory["inventory_id"],
                inventory["centre_id"],
                5,
            ),
            "Allocation exceeds the remaining shelter request quantity",
        )

        print("Request quantity limit: PASS")

    finally:
        cleanup(inventory, request)


def test_wrong_centre():
    inventory, request = make_test_records(100, 50)

    try:
        expect_value_error(
            lambda: create_allocation(
                request["request_id"],
                inventory["inventory_id"],
                "CTR-WRONG",
                5,
            ),
            "Inventory does not belong to this centre",
        )

        print("Centre ownership validation: PASS")

    finally:
        cleanup(inventory, request)


def test_closed_request():
    inventory, request = make_test_records(100, 50)

    try:
        requests_table.update_item(
            Key={"request_id": request["request_id"]},
            UpdateExpression="SET #status = :status",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":status": "fulfilled"},
        )

        expect_value_error(
            lambda: create_allocation(
                request["request_id"],
                inventory["inventory_id"],
                inventory["centre_id"],
                5,
            ),
            "Shelter request is not open",
        )

        print("Closed request validation: PASS")

    finally:
        cleanup(inventory, request)


if __name__ == "__main__":
    test_successful_allocation()
    test_insufficient_inventory()
    test_request_quantity_limit()
    test_wrong_centre()
    test_closed_request()

    print("\nAll allocation tests passed!")
