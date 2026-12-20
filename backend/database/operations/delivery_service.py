
from datetime import datetime, timezone
from uuid import uuid4

from boto3.dynamodb.types import TypeSerializer
from boto3.dynamodb.conditions import Attr
from botocore.exceptions import ClientError

from backend.database.db_client import client, dynamodb


allocations_table = dynamodb.Table("Allocations")
inventory_table = dynamodb.Table("Inventory")
requests_table = dynamodb.Table("ShelterRequests")
deliveries_table = dynamodb.Table("Deliveries")
mappings_table = dynamodb.Table("AllocationDeliveries")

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


def validate_allocation_ids(allocation_ids):
    if not isinstance(allocation_ids, list) or not allocation_ids:
        raise ValueError(
            "A delivery must contain at least one allocation."
        )

    if len(allocation_ids) > 49:
        raise ValueError(
            "A delivery can contain at most 49 allocations."
        )

    if any(
        not isinstance(allocation_id, str) or not allocation_id.strip()
        for allocation_id in allocation_ids
    ):
        raise ValueError("Invalid allocation ID.")

    if len(set(allocation_ids)) != len(allocation_ids):
        raise ValueError("Duplicate allocation IDs were provided.")

    return allocation_ids


def get_allocation_context(allocation_id, centre_id):
    allocation = allocations_table.get_item(
        Key={"allocation_id": allocation_id},
        ConsistentRead=True,
    ).get("Item")

    if not allocation:
        raise ValueError(
            f"Allocation {allocation_id} was not found."
        )

    if allocation["status"] != "reserved":
        raise ValueError(
            f"Allocation {allocation_id} is not reserved."
        )

    inventory = inventory_table.get_item(
        Key={"inventory_id": allocation["inventory_id"]},
        ConsistentRead=True,
    ).get("Item")

    if not inventory:
        raise ValueError(
            f"Inventory for allocation {allocation_id} was not found."
        )

    if inventory["centre_id"] != centre_id:
        raise ValueError(
            f"Allocation {allocation_id} does not belong to this centre."
        )

    request = requests_table.get_item(
        Key={"request_id": allocation["request_id"]},
        ConsistentRead=True,
    ).get("Item")

    if not request:
        raise ValueError(
            f"Shelter request for allocation {allocation_id} was not found."
        )

    if request["status"] != "open":
        raise ValueError(
            f"Shelter request for allocation {allocation_id} is not open."
        )

    return {
        "allocation": allocation,
        "inventory": inventory,
        "request": request,
    }


def validate_same_destination(contexts):
    first = contexts[0]
    first_request = first["request"]
    first_inventory = first["inventory"]

    destination = (
        first_request["shelter_id"],
        first_request["address"],
        first_request["latitude"],
        first_request["longitude"],
    )

    centre_id = first_inventory["centre_id"]

    for context in contexts[1:]:
        request = context["request"]
        inventory = context["inventory"]

        current_destination = (
            request["shelter_id"],
            request["address"],
            request["latitude"],
            request["longitude"],
        )

        if inventory["centre_id"] != centre_id:
            raise ValueError(
                "All allocations must originate from the same collection centre."
            )

        if current_destination != destination:
            raise ValueError(
                "All allocations must have the same destination shelter and address."
            )


def get_existing_delivery_contexts(delivery_id, centre_id):
    contexts = []
    last_key = None

    while True:
        query_args = {
            "FilterExpression": Attr("delivery_id").eq(delivery_id),
            "ConsistentRead": True,
        }

        if last_key:
            query_args["ExclusiveStartKey"] = last_key

        response = mappings_table.scan(**query_args)

        for mapping in response.get("Items", []):
            contexts.append(
                get_allocation_context(
                    mapping["allocation_id"],
                    centre_id,
                )
            )

        last_key = response.get("LastEvaluatedKey")

        if not last_key:
            break

    return contexts


def execute_transaction(transaction_items):
    try:
        client.transact_write_items(
            TransactItems=transaction_items
        )

    except ClientError as error:
        error_code = error.response["Error"]["Code"]
        error_message = error.response["Error"].get("Message", "")

        if error_code == "TransactionCanceledException":
            raise ValueError(
                "The delivery could not be saved. "
                "An allocation or delivery may have changed. "
                "Please refresh and try again."
            ) from error

        if error_code == "ValidationException":
            raise RuntimeError(
                f"Invalid DynamoDB delivery transaction: {error_message}"
            ) from error

        raise


def create_delivery(centre_id, allocation_ids):
    allocation_ids = validate_allocation_ids(allocation_ids)

    contexts = [
        get_allocation_context(allocation_id, centre_id)
        for allocation_id in allocation_ids
    ]

    validate_same_destination(contexts)

    delivery_id = f"DLV-{uuid4().hex[:12].upper()}"
    now = timestamp()

    delivery = {
        "delivery_id": delivery_id,
        "status": "available",
        "created_at": now,
        "updated_at": now,
    }

    transaction_items = [
        {
            "Put": {
                "TableName": "Deliveries",
                "Item": serialize_item(delivery),
                "ConditionExpression": (
                    "attribute_not_exists(delivery_id)"
                ),
            }
        }
    ]

    for allocation_id in allocation_ids:
        transaction_items.append(
            {
                "ConditionCheck": {
                    "TableName": "Allocations",
                    "Key": serialize_item({
                        "allocation_id": allocation_id,
                    }),
                    "ConditionExpression": "#status = :reserved",
                    "ExpressionAttributeNames": {
                        "#status": "status",
                    },
                    "ExpressionAttributeValues": serialize_values({
                        ":reserved": "reserved",
                    }),
                }
            }
        )

        transaction_items.append(
            {
                "Put": {
                    "TableName": "AllocationDeliveries",
                    "Item": serialize_item({
                        "allocation_id": allocation_id,
                        "delivery_id": delivery_id,
                        "created_at": now,
                    }),
                    "ConditionExpression": (
                        "attribute_not_exists(allocation_id)"
                    ),
                }
            }
        )

    execute_transaction(transaction_items)

    return delivery


def add_allocations_to_delivery(
    delivery_id,
    centre_id,
    allocation_ids,
):
    allocation_ids = validate_allocation_ids(allocation_ids)

    delivery = deliveries_table.get_item(
        Key={"delivery_id": delivery_id},
        ConsistentRead=True,
    ).get("Item")

    if not delivery:
        raise ValueError("Delivery not found.")

    if delivery["status"] != "available":
        raise ValueError(
            "Allocations can only be added to available deliveries."
        )

    existing_contexts = get_existing_delivery_contexts(
        delivery_id,
        centre_id,
    )

    if not existing_contexts:
        raise ValueError(
            "Delivery has no allocations. Its contents cannot be modified."
        )

    new_contexts = [
        get_allocation_context(allocation_id, centre_id)
        for allocation_id in allocation_ids
    ]

    validate_same_destination(existing_contexts + new_contexts)

    now = timestamp()

    transaction_items = [
        {
            "Update": {
                "TableName": "Deliveries",
                "Key": serialize_item({
                    "delivery_id": delivery_id,
                }),
                "UpdateExpression": "SET updated_at = :now",
                "ConditionExpression": (
                    "#status = :available "
                    "AND updated_at = :old_updated"
                ),
                "ExpressionAttributeNames": {
                    "#status": "status",
                },
                "ExpressionAttributeValues": serialize_values({
                    ":available": "available",
                    ":old_updated": delivery["updated_at"],
                    ":now": now,
                }),
            }
        }
    ]

    for allocation_id in allocation_ids:
        transaction_items.append(
            {
                "ConditionCheck": {
                    "TableName": "Allocations",
                    "Key": serialize_item({
                        "allocation_id": allocation_id,
                    }),
                    "ConditionExpression": "#status = :reserved",
                    "ExpressionAttributeNames": {
                        "#status": "status",
                    },
                    "ExpressionAttributeValues": serialize_values({
                        ":reserved": "reserved",
                    }),
                }
            }
        )

        transaction_items.append(
            {
                "Put": {
                    "TableName": "AllocationDeliveries",
                    "Item": serialize_item({
                        "allocation_id": allocation_id,
                        "delivery_id": delivery_id,
                        "created_at": now,
                    }),
                    "ConditionExpression": (
                        "attribute_not_exists(allocation_id)"
                    ),
                }
            }
        )

    execute_transaction(transaction_items)

    return {
        "delivery_id": delivery_id,
        "added_allocation_ids": allocation_ids,
        "updated_at": now,
    }
