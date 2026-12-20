
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from backend.database.db_client import dynamodb
from backend.database.repositories import (
    get_user,
    get_user_role,
    get_user_by_email,
    get_shelter,
    get_shelter_by_owner,
    get_collection_centre,
    get_collection_centres_by_owner,
    get_assistance_report,
    list_reports_by_reporter,
    list_reports_by_status,
    get_shelter_request,
    list_requests_by_shelter,
    list_requests_by_status,
    get_inventory_item,
    list_inventory_by_centre,
    get_allocation,
    list_allocations_by_request,
    list_allocations_by_inventory,
    get_delivery,
    list_deliveries_by_volunteer,
    list_available_deliveries,
    get_allocation_delivery,
    list_mappings_by_delivery,
    list_mappings_by_allocation,
    get_delivery_allocations,
    claim_delivery,
    release_delivery,
    pickup_delivery,
    mark_delivery_in_transit,
    confirm_delivery_receipt,
)


deliveries_table = dynamodb.Table("Deliveries")
mappings_table = dynamodb.Table("AllocationDeliveries")
allocations_table = dynamodb.Table("Allocations")
inventory_table = dynamodb.Table("Inventory")
requests_table = dynamodb.Table("ShelterRequests")


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def test_users():
    user_id = "USR-RICH-REPORTER-001"

    user = get_user(user_id)
    assert user is not None
    assert user["role"] == "reporter"
    assert user["is_active"] is True

    assert get_user_role(user_id) == "reporter"

    email_user = get_user_by_email(
        "rich.reporter@warmconnect.demo"
    )
    assert email_user is not None
    assert email_user["user_id"] == user_id

    print("Users: PASS")


def test_shelters():
    shelter_id = "SHL-RICH-001"
    owner_id = "USR-RICH-SHELTER-001"

    shelter = get_shelter(shelter_id)
    assert shelter is not None
    assert shelter["owner_id"] == owner_id

    shelters = get_shelter_by_owner(owner_id)
    assert any(
        item["shelter_id"] == shelter_id
        for item in shelters
    )

    print("Shelters: PASS")


def test_collection_centres():
    centre_id = "CTR-RICH-001"
    owner_id = "USR-RICH-CENTRE-001"

    centre = get_collection_centre(centre_id)
    assert centre is not None
    assert centre["owner_id"] == owner_id

    centres = get_collection_centres_by_owner(owner_id)
    assert any(
        item["centre_id"] == centre_id
        for item in centres
    )

    print("Collection centres: PASS")


def test_reports():
    report_id = "REP-RICH-001"
    reporter_id = "USR-RICH-REPORTER-001"

    report = get_assistance_report(report_id)
    assert report is not None
    assert report["status"] == "approved"

    reports = list_reports_by_reporter(reporter_id)
    assert len(reports) == 4
    assert any(
        item["report_id"] == report_id
        for item in reports
    )

    approved_reports = list_reports_by_status("approved")
    assert any(
        item["report_id"] == report_id
        for item in approved_reports
    )

    print("Assistance reports: PASS")


def test_shelter_requests():
    request_id = "REQ-RICH-001"
    shelter_id = "SHL-RICH-001"

    request = get_shelter_request(request_id)
    assert request is not None
    assert request["item_name"] == "Winter Jackets"

    requests = list_requests_by_shelter(shelter_id)
    assert len(requests) == 3
    assert any(
        item["request_id"] == request_id
        for item in requests
    )

    open_requests = list_requests_by_status("open")
    assert len(open_requests) == 6

    print("Shelter requests: PASS")


def test_inventory():
    inventory_id = "INV-RICH-001"
    centre_id = "CTR-RICH-001"

    item = get_inventory_item(inventory_id)
    assert item is not None
    assert item["item_name"] == "Winter Jackets"

    inventory = list_inventory_by_centre(centre_id)
    assert len(inventory) == 3
    assert any(
        item["inventory_id"] == inventory_id
        for item in inventory
    )

    print("Inventory: PASS")


def test_allocations():
    allocation_id = "ALC-RICH-001"
    request_id = "REQ-RICH-001"
    inventory_id = "INV-RICH-001"

    allocation = get_allocation(allocation_id)
    assert allocation is not None
    assert allocation["status"] == "reserved"

    request_allocations = list_allocations_by_request(request_id)
    assert any(
        item["allocation_id"] == allocation_id
        for item in request_allocations
    )

    inventory_allocations = list_allocations_by_inventory(
        inventory_id
    )
    assert any(
        item["allocation_id"] == allocation_id
        for item in inventory_allocations
    )

    print("Allocations: PASS")


def test_deliveries():
    delivery_id = "DLV-RICH-001"
    volunteer_id = "USR-RICH-VOLUNTEER-001"

    delivery = get_delivery(delivery_id)
    assert delivery is not None
    assert delivery["status"] == "available"

    volunteer_deliveries = list_deliveries_by_volunteer(
        volunteer_id
    )
    assert any(
        item["delivery_id"] == "DLV-RICH-002"
        for item in volunteer_deliveries
    )

    available_deliveries = list_available_deliveries()
    assert any(
        item["delivery_id"] == delivery_id
        for item in available_deliveries
    )

    print("Deliveries: PASS")


def test_allocation_deliveries():
    allocation_id = "ALC-RICH-001"
    delivery_id = "DLV-RICH-001"

    mapping = get_allocation_delivery(allocation_id)

    assert mapping is not None
    assert mapping["allocation_id"] == allocation_id
    assert mapping["delivery_id"] == delivery_id

    allocation_mappings = list_mappings_by_allocation(
        allocation_id
    )

    assert len(allocation_mappings) == 1
    assert allocation_mappings[0]["delivery_id"] == delivery_id

    mappings = list_mappings_by_delivery(delivery_id)

    assert len(mappings) == 3
    assert all(
        item["delivery_id"] == delivery_id
        for item in mappings
    )

    allocations = get_delivery_allocations(delivery_id)

    assert len(allocations) == 3

    allocation_ids = {
        item["allocation_id"]
        for item in allocations
    }

    assert allocation_ids == {
        "ALC-RICH-001",
        "ALC-RICH-002",
        "ALC-RICH-003",
    }

    print("Allocation-delivery mappings: PASS")


def make_volunteer_records(allocation_count=2, allocated_quantity=20):
    suffix = uuid4().hex[:10].upper()
    now = timestamp()

    volunteer_id = f"USR-VOL-{suffix}"
    delivery_id = f"DLV-VOL-{suffix}"
    inventory_id = f"INV-VOL-{suffix}"

    inventory = {
        "inventory_id": inventory_id,
        "centre_id": f"CTR-VOL-{suffix}",
        "item_name": "Test Rice",
        "category": "food",
        "condition": "good",
        "quantity": Decimal("100"),
        "allocated_quantity": Decimal(str(allocated_quantity)),
        "dispatched_quantity": Decimal("0"),
        "address": "Test Centre",
        "latitude": Decimal("28.6"),
        "longitude": Decimal("77.2"),
        "created_at": now,
        "updated_at": now,
    }

    inventory_table.put_item(Item=inventory)

    allocations = []
    requests = []
    mappings = []

    for index in range(allocation_count):
        request_id = f"REQ-VOL-{suffix}-{index}"
        allocation_id = f"ALC-VOL-{suffix}-{index}"

        request = {
            "request_id": request_id,
            "shelter_id": f"SHL-VOL-{suffix}",
            "item_name": "Rice",
            "category": "food",
            "quantity": Decimal("50"),
            "allocated_quantity": Decimal("10"),
            "fulfilled_quantity": Decimal("0"),
            "urgency": "high",
            "address": "Test Shelter",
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

        mapping = {
            "allocation_id": allocation_id,
            "delivery_id": delivery_id,
            "created_at": now,
        }

        requests_table.put_item(Item=request)
        allocations_table.put_item(Item=allocation)
        mappings_table.put_item(Item=mapping)

        requests.append(request)
        allocations.append(allocation)
        mappings.append(mapping)

    delivery = {
        "delivery_id": delivery_id,
        "status": "available",
        "created_at": now,
        "updated_at": now,
    }

    deliveries_table.put_item(Item=delivery)

    return {
        "delivery": delivery,
        "inventory": inventory,
        "allocations": allocations,
        "requests": requests,
        "mappings": mappings,
        "volunteer_id": volunteer_id,
    }


def prepare_receipt_records(allocation_count=2):
    records = make_volunteer_records(
        allocation_count=allocation_count,
        allocated_quantity=allocation_count * 10,
    )

    delivery_id = records["delivery"]["delivery_id"]

    deliveries_table.update_item(
        Key={"delivery_id": delivery_id},
        UpdateExpression="SET #status = :in_transit",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={
            ":in_transit": "in_transit",
        },
    )

    for allocation in records["allocations"]:
        allocations_table.update_item(
            Key={"allocation_id": allocation["allocation_id"]},
            UpdateExpression="SET #status = :dispatched",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={
                ":dispatched": "dispatched",
            },
        )

    return records



def cleanup_volunteer_records(records):
    deliveries_table.delete_item(
        Key={"delivery_id": records["delivery"]["delivery_id"]}
    )

    for mapping in records["mappings"]:
        mappings_table.delete_item(
            Key={"allocation_id": mapping["allocation_id"]}
        )

    for allocation in records["allocations"]:
        allocations_table.delete_item(
            Key={"allocation_id": allocation["allocation_id"]}
        )

    for request in records["requests"]:
        requests_table.delete_item(
            Key={"request_id": request["request_id"]}
        )

    inventory_table.delete_item(
        Key={"inventory_id": records["inventory"]["inventory_id"]}
    )


def expect_value_error(function, expected_message):
    try:
        function()
    except ValueError as error:
        assert expected_message.lower() in str(error).lower(), str(error)
    else:
        raise AssertionError("Expected ValueError was not raised")


def test_claim_and_release_delivery():
    records = make_volunteer_records(0)

    try:
        delivery_id = records["delivery"]["delivery_id"]
        volunteer_id = records["volunteer_id"]

        claimed = claim_delivery(delivery_id, volunteer_id)

        assert claimed["status"] == "claimed"
        assert claimed["volunteer_id"] == volunteer_id
        assert claimed.get("claimed_at")

        released = release_delivery(delivery_id, volunteer_id)

        assert released["status"] == "available"
        assert "volunteer_id" not in released
        assert "claimed_at" not in released

        print("Volunteer claim and release: PASS")

    finally:
        cleanup_volunteer_records(records)


def test_pickup_delivery():
    records = make_volunteer_records(2)

    try:
        delivery_id = records["delivery"]["delivery_id"]
        volunteer_id = records["volunteer_id"]
        inventory_id = records["inventory"]["inventory_id"]

        claim_delivery(delivery_id, volunteer_id)

        result = pickup_delivery(delivery_id, volunteer_id)

        assert result["status"] == "picked_up"
        assert result["picked_up_at"]

        delivery = deliveries_table.get_item(
            Key={"delivery_id": delivery_id},
            ConsistentRead=True,
        )["Item"]

        assert delivery["status"] == "picked_up"

        inventory = inventory_table.get_item(
            Key={"inventory_id": inventory_id},
            ConsistentRead=True,
        )["Item"]

        assert inventory["allocated_quantity"] == Decimal("0")
        assert inventory["dispatched_quantity"] == Decimal("20")

        for allocation in records["allocations"]:
            saved = allocations_table.get_item(
                Key={"allocation_id": allocation["allocation_id"]},
                ConsistentRead=True,
            )["Item"]

            assert saved["status"] == "dispatched"
            assert saved.get("dispatched_at")

        print("Atomic pickup with shared inventory: PASS")

    finally:
        cleanup_volunteer_records(records)


def test_wrong_volunteer_cannot_pickup():
    records = make_volunteer_records()

    try:
        claim_delivery(
            records["delivery"]["delivery_id"],
            records["volunteer_id"],
        )

        expect_value_error(
            lambda: pickup_delivery(
                records["delivery"]["delivery_id"],
                "USR-WRONG",
            ),
            "assigned to a claimed delivery",
        )

        print("Wrong volunteer rejected at pickup: PASS")

    finally:
        cleanup_volunteer_records(records)


def test_delivery_without_allocations_cannot_be_picked_up():
    records = make_volunteer_records(0)

    try:
        claim_delivery(
            records["delivery"]["delivery_id"],
            records["volunteer_id"],
        )

        expect_value_error(
            lambda: pickup_delivery(
                records["delivery"]["delivery_id"],
                records["volunteer_id"],
            ),
            "no allocations",
        )

        print("Pickup without allocations rejected: PASS")

    finally:
        cleanup_volunteer_records(records)


def test_insufficient_allocated_inventory_rejected():
    records = make_volunteer_records(
        allocation_count=2,
        allocated_quantity=5,
    )

    try:
        claim_delivery(
            records["delivery"]["delivery_id"],
            records["volunteer_id"],
        )

        expect_value_error(
            lambda: pickup_delivery(
                records["delivery"]["delivery_id"],
                records["volunteer_id"],
            ),
            "insufficient allocated quantity",
        )

        inventory = inventory_table.get_item(
            Key={
                "inventory_id": records["inventory"]["inventory_id"],
            },
            ConsistentRead=True,
        )["Item"]

        assert inventory["allocated_quantity"] == Decimal("5")
        assert inventory["dispatched_quantity"] == Decimal("0")

        delivery = deliveries_table.get_item(
            Key={
                "delivery_id": records["delivery"]["delivery_id"],
            },
            ConsistentRead=True,
        )["Item"]

        assert delivery["status"] == "claimed"

        print("Insufficient allocated inventory rejected: PASS")

    finally:
        cleanup_volunteer_records(records)


def test_mark_delivery_in_transit():
    records = make_volunteer_records(0)

    try:
        delivery_id = records["delivery"]["delivery_id"]
        volunteer_id = records["volunteer_id"]

        claim_delivery(delivery_id, volunteer_id)

        deliveries_table.update_item(
            Key={"delivery_id": delivery_id},
            UpdateExpression="SET #status = :picked_up",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":picked_up": "picked_up"},
        )

        result = mark_delivery_in_transit(
            delivery_id,
            volunteer_id,
        )

        assert result["status"] == "in_transit"

        print("Picked-up delivery moved into transit: PASS")

    finally:
        cleanup_volunteer_records(records)


def test_wrong_volunteer_cannot_mark_in_transit():
    records = make_volunteer_records(0)

    try:
        delivery_id = records["delivery"]["delivery_id"]
        volunteer_id = records["volunteer_id"]

        claim_delivery(delivery_id, volunteer_id)

        deliveries_table.update_item(
            Key={"delivery_id": delivery_id},
            UpdateExpression="SET #status = :picked_up",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":picked_up": "picked_up"},
        )

        expect_value_error(
            lambda: mark_delivery_in_transit(
                delivery_id,
                "USR-WRONG",
            ),
            "assigned volunteer",
        )

        print("Wrong volunteer rejected at transit: PASS")

    finally:
        cleanup_volunteer_records(records)


def test_delivery_must_be_picked_up_before_transit():
    records = make_volunteer_records(0)

    try:
        claim_delivery(
            records["delivery"]["delivery_id"],
            records["volunteer_id"],
        )

        expect_value_error(
            lambda: mark_delivery_in_transit(
                records["delivery"]["delivery_id"],
                records["volunteer_id"],
            ),
            "picked-up delivery",
        )

        print("Transit before pickup rejected: PASS")

    finally:
        cleanup_volunteer_records(records)


def test_confirm_delivery_receipt():
    records = prepare_receipt_records(2)

    try:
        delivery_id = records["delivery"]["delivery_id"]
        shelter_id = records["requests"][0]["shelter_id"]

        # First request should become fully fulfilled.
        requests_table.update_item(
            Key={
                "request_id": records["requests"][0]["request_id"],
            },
            UpdateExpression="SET quantity = :quantity",
            ExpressionAttributeValues={
                ":quantity": Decimal("10"),
            },
        )

        result = confirm_delivery_receipt(
            delivery_id,
            shelter_id,
        )

        assert result["status"] == "delivered"
        assert result["delivered_at"]
        assert result["confirmed_requests"] == 2

        delivery = deliveries_table.get_item(
            Key={"delivery_id": delivery_id},
            ConsistentRead=True,
        )["Item"]

        assert delivery["status"] == "delivered"
        assert delivery.get("delivered_at")

        first_request = requests_table.get_item(
            Key={
                "request_id": records["requests"][0]["request_id"],
            },
            ConsistentRead=True,
        )["Item"]

        assert first_request["allocated_quantity"] == Decimal("0")
        assert first_request["fulfilled_quantity"] == Decimal("10")
        assert first_request["status"] == "fulfilled"

        second_request = requests_table.get_item(
            Key={
                "request_id": records["requests"][1]["request_id"],
            },
            ConsistentRead=True,
        )["Item"]

        assert second_request["allocated_quantity"] == Decimal("0")
        assert second_request["fulfilled_quantity"] == Decimal("10")
        assert second_request["status"] == "open"

        print("Atomic shelter receipt confirmation: PASS")

    finally:
        cleanup_volunteer_records(records)


def test_wrong_shelter_cannot_confirm_delivery():
    records = prepare_receipt_records(1)

    try:
        delivery_id = records["delivery"]["delivery_id"]

        expect_value_error(
            lambda: confirm_delivery_receipt(
                delivery_id,
                "SHL-WRONG",
            ),
            "another shelter",
        )

        delivery = deliveries_table.get_item(
            Key={"delivery_id": delivery_id},
            ConsistentRead=True,
        )["Item"]

        assert delivery["status"] == "in_transit"

        request = requests_table.get_item(
            Key={
                "request_id": records["requests"][0]["request_id"],
            },
            ConsistentRead=True,
        )["Item"]

        assert request["allocated_quantity"] == Decimal("10")
        assert request["fulfilled_quantity"] == Decimal("0")

        print("Wrong shelter rejected at receipt: PASS")

    finally:
        cleanup_volunteer_records(records)


def test_insufficient_request_allocation_rejected():
    records = prepare_receipt_records(1)

    try:
        delivery_id = records["delivery"]["delivery_id"]
        request_id = records["requests"][0]["request_id"]
        shelter_id = records["requests"][0]["shelter_id"]

        requests_table.update_item(
            Key={"request_id": request_id},
            UpdateExpression="SET allocated_quantity = :quantity",
            ExpressionAttributeValues={
                ":quantity": Decimal("5"),
            },
        )

        expect_value_error(
            lambda: confirm_delivery_receipt(
                delivery_id,
                shelter_id,
            ),
            "insufficient allocated quantity",
        )

        delivery = deliveries_table.get_item(
            Key={"delivery_id": delivery_id},
            ConsistentRead=True,
        )["Item"]

        assert delivery["status"] == "in_transit"

        request = requests_table.get_item(
            Key={"request_id": request_id},
            ConsistentRead=True,
        )["Item"]

        assert request["allocated_quantity"] == Decimal("5")
        assert request["fulfilled_quantity"] == Decimal("0")

        print("Insufficient request allocation rejected: PASS")

    finally:
        cleanup_volunteer_records(records)


def test_delivery_without_allocations_cannot_be_confirmed():
    records = prepare_receipt_records(0)

    try:
        expect_value_error(
            lambda: confirm_delivery_receipt(
                records["delivery"]["delivery_id"],
                "SHL-VOL-TEST",
            ),
            "no allocations",
        )

        print("Receipt without allocations rejected: PASS")

    finally:
        cleanup_volunteer_records(records)


if __name__ == "__main__":
    test_users()
    test_shelters()
    test_collection_centres()
    test_reports()
    test_shelter_requests()
    test_inventory()
    test_allocations()
    test_deliveries()
    test_allocation_deliveries()

    test_claim_and_release_delivery()
    test_pickup_delivery()
    test_wrong_volunteer_cannot_pickup()
    test_delivery_without_allocations_cannot_be_picked_up()
    test_insufficient_allocated_inventory_rejected()
    test_mark_delivery_in_transit()
    test_wrong_volunteer_cannot_mark_in_transit()
    test_delivery_must_be_picked_up_before_transit()

    test_confirm_delivery_receipt()
    test_wrong_shelter_cannot_confirm_delivery()
    test_insufficient_request_allocation_rejected()
    test_delivery_without_allocations_cannot_be_confirmed()

    print("\nAll repository tests passed!")
