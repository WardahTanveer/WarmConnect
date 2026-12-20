
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

from backend.database.db_client import client, dynamodb


inventory_table = dynamodb.Table("Inventory")
requests_table = dynamodb.Table("ShelterRequests")

serializer = TypeSerializer()


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def serialize_values(values):
    return {
        key: serializer.serialize(value)
        for key, value in values.items()
    }


def serialize_item(item):
    return {
        key: serializer.serialize(value)
        for key, value in item.items()
    }


def create_allocation(request_id, inventory_id, centre_id, quantity):
    quantity = Decimal(str(quantity))

    # Validate allocation quantity
    if quantity <= 0 or quantity != quantity.to_integral_value():
        raise ValueError(
            "Quantity must be a whole number greater than zero"
        )

    # 1. Read inventory
    inventory = inventory_table.get_item(
        Key={"inventory_id": inventory_id},
        ConsistentRead=True,
    ).get("Item")

    if not inventory:
        raise ValueError("Inventory item not found")

    if inventory["centre_id"] != centre_id:
        raise ValueError("Inventory does not belong to this centre")

    stock_quantity = Decimal(str(inventory["quantity"]))
    allocated_stock = Decimal(str(inventory["allocated_quantity"]))
    dispatched_stock = Decimal(str(inventory["dispatched_quantity"]))

    available_stock = (
        stock_quantity - allocated_stock - dispatched_stock
    )

    if available_stock < quantity:
        raise ValueError("Insufficient available stock")

    new_allocated_stock = allocated_stock + quantity

    # 2. Read shelter request
    request = requests_table.get_item(
        Key={"request_id": request_id},
        ConsistentRead=True,
    ).get("Item")

    if not request:
        raise ValueError("Shelter request not found")

    if request["status"] != "open":
        raise ValueError("Shelter request is not open")

    requested_quantity = Decimal(str(request["quantity"]))
    allocated_request = Decimal(str(request["allocated_quantity"]))
    fulfilled_request = Decimal(str(request["fulfilled_quantity"]))

    remaining_quantity = (
        requested_quantity - allocated_request - fulfilled_request
    )

    if remaining_quantity < quantity:
        raise ValueError(
            "Allocation exceeds the remaining shelter request quantity"
        )

    new_allocated_request = allocated_request + quantity

    # 3. Build allocation record
    allocation_id = f"ALC-{uuid4().hex[:12].upper()}"
    now = timestamp()

    allocation = {
        "allocation_id": allocation_id,
        "request_id": request_id,
        "inventory_id": inventory_id,
        "quantity": quantity,
        "status": "reserved",
        "created_at": now,
    }

    # 4. Build atomic transaction
    transaction_items = [
        {
            "Update": {
                "TableName": "Inventory",
                "Key": serialize_item({
                    "inventory_id": inventory_id,
                }),
                "UpdateExpression": (
                    "SET allocated_quantity = :new_allocated, "
                    "updated_at = :now"
                ),
                "ConditionExpression": (
                    "centre_id = :centre "
                    "AND quantity = :old_quantity "
                    "AND allocated_quantity = :old_allocated "
                    "AND dispatched_quantity = :old_dispatched"
                ),
                "ExpressionAttributeValues": serialize_values({
                    ":centre": centre_id,
                    ":old_quantity": stock_quantity,
                    ":old_allocated": allocated_stock,
                    ":old_dispatched": dispatched_stock,
                    ":new_allocated": new_allocated_stock,
                    ":now": now,
                }),
            }
        },
        {
            "Update": {
                "TableName": "ShelterRequests",
                "Key": serialize_item({
                    "request_id": request_id,
                }),
                "UpdateExpression": (
                    "SET allocated_quantity = :new_allocated"
                ),
                "ConditionExpression": (
                    "#status = :open "
                    "AND quantity = :old_quantity "
                    "AND allocated_quantity = :old_allocated "
                    "AND fulfilled_quantity = :old_fulfilled"
                ),
                "ExpressionAttributeNames": {
                    "#status": "status",
                },
                "ExpressionAttributeValues": serialize_values({
                    ":open": "open",
                    ":old_quantity": requested_quantity,
                    ":old_allocated": allocated_request,
                    ":old_fulfilled": fulfilled_request,
                    ":new_allocated": new_allocated_request,
                }),
            }
        },
        {
            "Put": {
                "TableName": "Allocations",
                "Item": serialize_item(allocation),
                "ConditionExpression": (
                    "attribute_not_exists(allocation_id)"
                ),
            }
        },
    ]

    # 5. Execute atomic transaction
    try:
        client.transact_write_items(
            TransactItems=transaction_items
        )

    except ClientError as error:
        error_code = error.response["Error"]["Code"]
        error_message = error.response["Error"].get("Message", "")

        if error_code == "TransactionCanceledException":
            raise ValueError(
                "Allocation could not be completed. "
                "Inventory or request quantities may have changed. "
                "Please refresh and try again."
            ) from error

        if error_code == "ValidationException":
            raise RuntimeError(
                f"Invalid DynamoDB allocation transaction: {error_message}"
            ) from error

        raise

    return allocation
