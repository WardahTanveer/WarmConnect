
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from backend.database.db_client import dynamodb
from backend.database.operations.delivery_service import (
    create_delivery,
    add_allocations_to_delivery,
)


allocations_table = dynamodb.Table("Allocations")
inventory_table = dynamodb.Table("Inventory")
requests_table = dynamodb.Table("ShelterRequests")
deliveries_table = dynamodb.Table("Deliveries")
mappings_table = dynamodb.Table("AllocationDeliveries")


def make_test_records(count=2):
    suffix = uuid4().hex[:10].upper()
    now = datetime.now(timezone.utc).isoformat()

    centre_id = f"CTR-TEST-{suffix}"
    shelter_id = f"SHL-TEST-{suffix}"

    records = []

    for index in range(count):
        inventory_id = f"INV-TEST-{suffix}-{index}"
        request_id = f"REQ-TEST-{suffix}-{index}"
        allocation_id = f"ALC-TEST-{suffix}-{index}"

        inventory = {
            "inventory_id": inventory_id,
            "centre_id": centre_id,
            "item_name": "Test Rice",
            "category": "food",
            "condition": "good",
            "quantity": Decimal("100"),
            "allocated_quantity": Decimal("10"),
            "dispatched_quantity": Decimal("0"),
            "address": "Test Centre Address",
            "latitude": Decimal("28.6"),
            "longitude": Decimal("77.2"),
            "created_at": now,
            "updated_at": now,
        }

        request = {
            "request_id": request_id,
            "shelter_id": shelter_id,
            "item_name": "Rice",
            "category": "food",
            "quantity": Decimal("50"),
            "allocated_quantity": Decimal("10"),
            "fulfilled_quantity": Decimal("0"),
            "urgency": "high",
            "address": "Test Shelter Address",
            "latitude": Decimal("28.7"),
            "longitude": Decimal("77.3"),
            "status": "open",
            "created_at": now,
        }

        allocation = {
            "allocation_id": allocation_id,
            "request_id": request_id,
            "inventory_id": inventory_id,
            "quantity": Decimal("10"),
            "status": "reserved",
            "created_at": now,
        }

        inventory_table.put_item(Item=inventory)
        requests_table.put_item(Item=request)
        allocations_table.put_item(Item=allocation)

        records.append({
            "inventory": inventory,
            "request": request,
            "allocation": allocation,
        })

    return centre_id, records


def cleanup(centre_id, records, delivery_ids=None):
    for record in records:
        allocation_id = record["allocation"]["allocation_id"]

        mappings_table.delete_item(
            Key={"allocation_id": allocation_id}
        )

        allocations_table.delete_item(
            Key={"allocation_id": allocation_id}
        )

        inventory_table.delete_item(
            Key={
                "inventory_id": record["inventory"]["inventory_id"]
            }
        )

        requests_table.delete_item(
            Key={
                "request_id": record["request"]["request_id"]
            }
        )

    for delivery_id in delivery_ids or []:
        deliveries_table.delete_item(
            Key={"delivery_id": delivery_id}
        )


def expect_value_error(function, expected_message):
    try:
        function()
    except ValueError as error:
        assert expected_message in str(error), str(error)
    else:
        raise AssertionError("Expected ValueError was not raised")


def test_create_delivery():
    centre_id, records = make_test_records(2)
    delivery_id = None

    try:
        allocation_ids = [
            record["allocation"]["allocation_id"]
            for record in records
        ]

        delivery = create_delivery(centre_id, allocation_ids)
        delivery_id = delivery["delivery_id"]

        saved_delivery = deliveries_table.get_item(
            Key={"delivery_id": delivery_id}
        )["Item"]

        assert saved_delivery["status"] == "available"

        for allocation_id in allocation_ids:
            mapping = mappings_table.get_item(
                Key={"allocation_id": allocation_id}
            )["Item"]

            assert mapping["delivery_id"] == delivery_id

        print("Create delivery with multiple allocations: PASS")

    finally:
        cleanup(
            centre_id,
            records,
            [delivery_id] if delivery_id else [],
        )


def test_empty_delivery_rejected():
    expect_value_error(
        lambda: create_delivery("CTR-TEST", []),
        "at least one allocation",
    )

    print("Empty delivery rejected: PASS")


def test_duplicate_allocation_ids_rejected():
    centre_id, records = make_test_records(1)

    try:
        allocation_id = records[0]["allocation"]["allocation_id"]

        expect_value_error(
            lambda: create_delivery(
                centre_id,
                [allocation_id, allocation_id],
            ),
            "Duplicate allocation IDs",
        )

        print("Duplicate allocation IDs rejected: PASS")

    finally:
        cleanup(centre_id, records)


def test_wrong_centre_rejected():
    centre_id, records = make_test_records(1)

    try:
        allocation_id = records[0]["allocation"]["allocation_id"]

        expect_value_error(
            lambda: create_delivery(
                "CTR-WRONG",
                [allocation_id],
            ),
            "does not belong to this centre",
        )

        print("Wrong collection centre rejected: PASS")

    finally:
        cleanup(centre_id, records)


def test_mismatched_destination_rejected():
    centre_id, records = make_test_records(2)

    try:
        second_request_id = records[1]["request"]["request_id"]

        requests_table.update_item(
            Key={"request_id": second_request_id},
            UpdateExpression="SET address = :address",
            ExpressionAttributeValues={
                ":address": "Different Shelter Address",
            },
        )

        allocation_ids = [
            record["allocation"]["allocation_id"]
            for record in records
        ]

        expect_value_error(
            lambda: create_delivery(centre_id, allocation_ids),
            "same destination shelter and address",
        )

        print("Mismatched destination rejected: PASS")

    finally:
        cleanup(centre_id, records)


def test_add_allocations_to_delivery():
    centre_id, records = make_test_records(2)
    delivery_id = None

    try:
        first_id = records[0]["allocation"]["allocation_id"]
        second_id = records[1]["allocation"]["allocation_id"]

        delivery = create_delivery(centre_id, [first_id])
        delivery_id = delivery["delivery_id"]

        result = add_allocations_to_delivery(
            delivery_id,
            centre_id,
            [second_id],
        )

        assert result["added_allocation_ids"] == [second_id]

        mappings = mappings_table.query(
            IndexName="DeliveryMappingsIndex",
            KeyConditionExpression=(
                __import__(
                    "boto3.dynamodb.conditions",
                    fromlist=["Key"],
                ).Key("delivery_id").eq(delivery_id)
            ),
        )["Items"]

        assert len(mappings) == 2

        print("Add allocations to available delivery: PASS")

    finally:
        cleanup(
            centre_id,
            records,
            [delivery_id] if delivery_id else [],
        )


def test_allocation_cannot_be_mapped_twice():
    centre_id, records = make_test_records(1)
    delivery_ids = []

    try:
        allocation_id = records[0]["allocation"]["allocation_id"]

        first_delivery = create_delivery(
            centre_id,
            [allocation_id],
        )
        delivery_ids.append(first_delivery["delivery_id"])

        expect_value_error(
            lambda: create_delivery(
                centre_id,
                [allocation_id],
            ),
            "could not be saved",
        )

        print("Allocation cannot belong to two deliveries: PASS")

    finally:
        cleanup(centre_id, records, delivery_ids)


def test_claimed_delivery_cannot_be_modified():
    centre_id, records = make_test_records(2)
    delivery_id = None

    try:
        first_id = records[0]["allocation"]["allocation_id"]
        second_id = records[1]["allocation"]["allocation_id"]

        delivery = create_delivery(centre_id, [first_id])
        delivery_id = delivery["delivery_id"]

        deliveries_table.update_item(
            Key={"delivery_id": delivery_id},
            UpdateExpression="SET #status = :claimed",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":claimed": "claimed"},
        )

        expect_value_error(
            lambda: add_allocations_to_delivery(
                delivery_id,
                centre_id,
                [second_id],
            ),
            "only be added to available deliveries",
        )

        print("Claimed delivery contents frozen: PASS")

    finally:
        cleanup(
            centre_id,
            records,
            [delivery_id] if delivery_id else [],
        )


if __name__ == "__main__":
    test_create_delivery()
    test_empty_delivery_rejected()
    test_duplicate_allocation_ids_rejected()
    test_wrong_centre_rejected()
    test_mismatched_destination_rejected()
    test_add_allocations_to_delivery()
    test_allocation_cannot_be_mapped_twice()
    test_claimed_delivery_cannot_be_modified()

    print("\nAll delivery tests passed!")
