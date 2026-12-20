
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal

from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

from backend.database.db_client import client, dynamodb


# DynamoDB tables
users_table = dynamodb.Table("Users")
shelters_table = dynamodb.Table("Shelters")
centres_table = dynamodb.Table("CollectionCentres")
reports_table = dynamodb.Table("AssistanceReports")
requests_table = dynamodb.Table("ShelterRequests")
inventory_table = dynamodb.Table("Inventory")
allocations_table = dynamodb.Table("Allocations")
deliveries_table = dynamodb.Table("Deliveries")
allocation_deliveries_table = dynamodb.Table("AllocationDeliveries")

serializer = TypeSerializer()


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def to_decimal(quantity):
    return Decimal(str(quantity))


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


def get_record(table, key):
    response = table.get_item(Key=key)
    return response.get("Item")


def put_record(table, record, primary_key):
    table.put_item(
        Item=record,
        ConditionExpression=f"attribute_not_exists({primary_key})",
    )
    return record


# USERS

def get_user(user_id):
    return get_record(users_table, {"user_id": user_id})


def get_user_role(user_id):
    user = get_user(user_id)
    return user.get("role") if user else None


def get_user_by_email(email):
    response = users_table.query(
        IndexName="EmailIndex",
        KeyConditionExpression=Key("email").eq(email.lower()),
    )
    items = response.get("Items", [])
    return items[0] if items else None


# SHELTERS

def get_shelter(shelter_id):
    return get_record(shelters_table, {"shelter_id": shelter_id})


def get_shelter_by_owner(owner_id):
    response = shelters_table.query(
        IndexName="ShelterOwnerIndex",
        KeyConditionExpression=Key("owner_id").eq(owner_id),
    )
    return response.get("Items", [])


# COLLECTION CENTRES

def get_collection_centre(centre_id):
    return get_record(centres_table, {"centre_id": centre_id})


def get_collection_centres_by_owner(owner_id):
    response = centres_table.query(
        IndexName="CentreOwnerIndex",
        KeyConditionExpression=Key("owner_id").eq(owner_id),
    )
    return response.get("Items", [])


# ASSISTANCE REPORTS

def create_assistance_report(report):
    record = dict(report)
    now = timestamp()

    record.setdefault("status", "pending")
    record.setdefault("created_at", now)
    record.setdefault("status_updated_at", now)

    return put_record(reports_table, record, "report_id")


def get_assistance_report(report_id):
    return get_record(reports_table, {"report_id": report_id})


def list_reports_by_reporter(reporter_id):
    response = reports_table.query(
        IndexName="ReporterReportsIndex",
        KeyConditionExpression=Key("reporter_id").eq(reporter_id),
        ScanIndexForward=False,
    )
    return response.get("Items", [])


def list_reports_by_status(status):
    response = reports_table.query(
        IndexName="ReportStatusIndex",
        KeyConditionExpression=Key("status").eq(status),
        ScanIndexForward=False,
    )
    return response.get("Items", [])


def update_report_status(report_id, status):
    response = reports_table.update_item(
        Key={"report_id": report_id},
        UpdateExpression="SET #status = :status, status_updated_at = :now",
        ConditionExpression="attribute_exists(report_id)",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={
            ":status": status,
            ":now": timestamp(),
        },
        ReturnValues="ALL_NEW",
    )
    return response["Attributes"]


# SHELTER REQUESTS

def create_shelter_request(request):
    record = dict(request)
    now = timestamp()

    record.setdefault("allocated_quantity", Decimal("0"))
    record.setdefault("fulfilled_quantity", Decimal("0"))
    record.setdefault("status", "open")
    record.setdefault("created_at", now)

    return put_record(requests_table, record, "request_id")


def get_shelter_request(request_id):
    return get_record(requests_table, {"request_id": request_id})


def list_requests_by_shelter(shelter_id):
    response = requests_table.query(
        IndexName="ShelterRequestsIndex",
        KeyConditionExpression=Key("shelter_id").eq(shelter_id),
        ScanIndexForward=False,
    )
    return response.get("Items", [])


def list_requests_by_status(status):
    response = requests_table.query(
        IndexName="RequestStatusIndex",
        KeyConditionExpression=Key("status").eq(status),
        ScanIndexForward=False,
    )
    return response.get("Items", [])


# INVENTORY

def get_inventory_item(inventory_id):
    return get_record(inventory_table, {"inventory_id": inventory_id})


def list_inventory_by_centre(centre_id):
    response = inventory_table.query(
        IndexName="CentreInventoryIndex",
        KeyConditionExpression=Key("centre_id").eq(centre_id),
    )
    return response.get("Items", [])


# ALLOCATIONS

def get_allocation(allocation_id):
    return get_record(allocations_table, {"allocation_id": allocation_id})


def list_allocations_by_request(request_id):
    response = allocations_table.query(
        IndexName="RequestAllocationsIndex",
        KeyConditionExpression=Key("request_id").eq(request_id),
        ScanIndexForward=False,
    )
    return response.get("Items", [])


def list_allocations_by_inventory(inventory_id):
    response = allocations_table.query(
        IndexName="InventoryAllocationsIndex",
        KeyConditionExpression=Key("inventory_id").eq(inventory_id),
        ScanIndexForward=False,
    )
    return response.get("Items", [])


# DELIVERIES

def get_delivery(delivery_id):
    return get_record(deliveries_table, {"delivery_id": delivery_id})


def create_delivery(delivery):
    record = dict(delivery)
    now = timestamp()

    record.setdefault("status", "available")
    record.setdefault("created_at", now)
    record.setdefault("updated_at", now)

    return put_record(deliveries_table, record, "delivery_id")


def list_deliveries_by_volunteer(volunteer_id):
    response = deliveries_table.query(
        IndexName="VolunteerDeliveriesIndex",
        KeyConditionExpression=Key("volunteer_id").eq(volunteer_id),
        ScanIndexForward=False,
    )
    return response.get("Items", [])


def list_available_deliveries():
    response = deliveries_table.query(
        IndexName="DeliveryStatusIndex",
        KeyConditionExpression=Key("status").eq("available"),
    )
    return response.get("Items", [])


def claim_delivery(delivery_id, volunteer_id):
    try:
        response = deliveries_table.update_item(
            Key={"delivery_id": delivery_id},
            UpdateExpression=(
                "SET volunteer_id = :volunteer_id, "
                "#status = :claimed, "
                "claimed_at = :now, "
                "updated_at = :now"
            ),
            ConditionExpression=(
                "#status = :available "
                "AND attribute_not_exists(volunteer_id)"
            ),
            ExpressionAttributeNames={
                "#status": "status",
            },
            ExpressionAttributeValues={
                ":volunteer_id": volunteer_id,
                ":available": "available",
                ":claimed": "claimed",
                ":now": timestamp(),
            },
            ReturnValues="ALL_NEW",
        )
        return response["Attributes"]

    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            raise ValueError(
                "This delivery is no longer available."
            ) from error
        raise


def release_delivery(delivery_id, volunteer_id):
    try:
        response = deliveries_table.update_item(
            Key={"delivery_id": delivery_id},
            UpdateExpression=(
                "SET #status = :available, updated_at = :now "
                "REMOVE volunteer_id, claimed_at"
            ),
            ConditionExpression=(
                "volunteer_id = :volunteer_id "
                "AND #status = :claimed"
            ),
            ExpressionAttributeNames={
                "#status": "status",
            },
            ExpressionAttributeValues={
                ":volunteer_id": volunteer_id,
                ":claimed": "claimed",
                ":available": "available",
                ":now": timestamp(),
            },
            ReturnValues="ALL_NEW",
        )
        return response["Attributes"]

    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            raise ValueError(
                "Delivery ownership or status has changed."
            ) from error
        raise


def _get_delivery_mappings_consistent(delivery_id):
    """
    Reads mappings using a strongly consistent table scan.

    The DeliveryMappingsIndex is eventually consistent, so it is
    not used for the pickup transaction's allocation discovery.
    """
    mappings = []
    last_key = None

    while True:
        scan_args = {
            "ConsistentRead": True,
            "FilterExpression": (
                "delivery_id = :delivery_id"
            ),
            "ExpressionAttributeValues": {
                ":delivery_id": delivery_id,
            },
        }

        if last_key:
            scan_args["ExclusiveStartKey"] = last_key

        response = allocation_deliveries_table.scan(**scan_args)
        mappings.extend(response.get("Items", []))

        last_key = response.get("LastEvaluatedKey")
        if not last_key:
            break

    return mappings


def pickup_delivery(delivery_id, volunteer_id):
    """
    Atomically:
    - Changes the delivery from claimed to picked_up.
    - Changes all mapped allocations from reserved to dispatched.
    - Moves quantities from allocated to dispatched inventory.

    Inventory quantities are aggregated by inventory_id so each
    inventory record is updated only once per transaction.
    """
    delivery = deliveries_table.get_item(
        Key={"delivery_id": delivery_id},
        ConsistentRead=True,
    ).get("Item")

    if not delivery:
        raise ValueError("Delivery not found.")

    if (
        delivery.get("status") != "claimed"
        or delivery.get("volunteer_id") != volunteer_id
    ):
        raise ValueError(
            "Only the volunteer assigned to a claimed delivery can pick it up."
        )

    mappings = _get_delivery_mappings_consistent(delivery_id)

    if not mappings:
        raise ValueError("This delivery has no allocations.")

    if len(mappings) > 49:
        raise ValueError("Delivery contains too many allocations.")

    allocation_records = []
    inventory_totals = defaultdict(Decimal)
    inventory_records = {}

    for mapping in mappings:
        allocation = allocations_table.get_item(
            Key={"allocation_id": mapping["allocation_id"]},
            ConsistentRead=True,
        ).get("Item")

        if not allocation:
            raise ValueError(
                f"Allocation {mapping['allocation_id']} was not found."
            )

        if allocation.get("status") != "reserved":
            raise ValueError(
                f"Allocation {mapping['allocation_id']} is not reserved."
            )

        inventory_id = allocation["inventory_id"]
        quantity = to_decimal(allocation["quantity"])

        if quantity <= 0:
            raise ValueError("Allocation quantity must be positive.")

        inventory = inventory_table.get_item(
            Key={"inventory_id": inventory_id},
            ConsistentRead=True,
        ).get("Item")

        if not inventory:
            raise ValueError(
                f"Inventory item {inventory_id} was not found."
            )

        inventory_records[inventory_id] = inventory
        inventory_totals[inventory_id] += quantity
        allocation_records.append(allocation)

    now = timestamp()

    transaction_items = [
        {
            "Update": {
                "TableName": "Deliveries",
                "Key": serialize_item({
                    "delivery_id": delivery_id,
                }),
                "UpdateExpression": (
                    "SET #status = :picked_up, "
                    "picked_up_at = :now, "
                    "updated_at = :now"
                ),
                "ConditionExpression": (
                    "#status = :claimed "
                    "AND volunteer_id = :volunteer_id"
                ),
                "ExpressionAttributeNames": {
                    "#status": "status",
                },
                "ExpressionAttributeValues": serialize_values({
                    ":claimed": "claimed",
                    ":picked_up": "picked_up",
                    ":volunteer_id": volunteer_id,
                    ":now": now,
                }),
            }
        }
    ]

    for allocation in allocation_records:
        transaction_items.append({
            "Update": {
                "TableName": "Allocations",
                "Key": serialize_item({
                    "allocation_id": allocation["allocation_id"],
                }),
                "UpdateExpression": (
                    "SET #status = :dispatched, dispatched_at = :now"
                ),
                "ConditionExpression": "#status = :reserved",
                "ExpressionAttributeNames": {
                    "#status": "status",
                },
                "ExpressionAttributeValues": serialize_values({
                    ":reserved": "reserved",
                    ":dispatched": "dispatched",
                    ":now": now,
                }),
            }
        })

    for inventory_id, quantity in inventory_totals.items():
        inventory = inventory_records[inventory_id]

        allocated = to_decimal(inventory["allocated_quantity"])
        dispatched = to_decimal(inventory["dispatched_quantity"])

        if allocated < quantity:
            raise ValueError(
                f"Insufficient allocated quantity for inventory {inventory_id}."
            )

        transaction_items.append({
            "Update": {
                "TableName": "Inventory",
                "Key": serialize_item({
                    "inventory_id": inventory_id,
                }),
                "UpdateExpression": (
                    "SET allocated_quantity = allocated_quantity - :quantity, "
                    "dispatched_quantity = dispatched_quantity + :quantity, "
                    "updated_at = :now"
                ),
                "ConditionExpression": (
                    "allocated_quantity = :old_allocated "
                    "AND dispatched_quantity = :old_dispatched "
                    "AND allocated_quantity >= :quantity"
                ),
                "ExpressionAttributeValues": serialize_values({
                    ":quantity": quantity,
                    ":old_allocated": allocated,
                    ":old_dispatched": dispatched,
                    ":now": now,
                }),
            }
        })

    try:
        client.transact_write_items(
            TransactItems=transaction_items
        )

    except ClientError as error:
        error_code = error.response["Error"]["Code"]
        error_message = error.response["Error"].get("Message", "")

        if error_code == "TransactionCanceledException":
            raise ValueError(
                "Pickup could not be completed. "
                "The delivery, allocations, or inventory may have changed. "
                "Please refresh and try again."
            ) from error

        if error_code == "ValidationException":
            raise RuntimeError(
                f"Invalid pickup transaction: {error_message}"
            ) from error

        raise

    return {
        "delivery_id": delivery_id,
        "status": "picked_up",
        "picked_up_at": now,
    }


def mark_delivery_in_transit(delivery_id, volunteer_id):
    """
    Changes a picked-up delivery to in_transit.
    Only its assigned volunteer can perform this transition.
    """
    try:
        response = deliveries_table.update_item(
            Key={"delivery_id": delivery_id},
            UpdateExpression=(
                "SET #status = :in_transit, updated_at = :now"
            ),
            ConditionExpression=(
                "#status = :picked_up "
                "AND volunteer_id = :volunteer_id"
            ),
            ExpressionAttributeNames={
                "#status": "status",
            },
            ExpressionAttributeValues={
                ":picked_up": "picked_up",
                ":in_transit": "in_transit",
                ":volunteer_id": volunteer_id,
                ":now": timestamp(),
            },
            ReturnValues="ALL_NEW",
        )
        return response["Attributes"]

    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            raise ValueError(
                "Only the assigned volunteer can move a picked-up delivery into transit."
            ) from error
        raise


def confirm_delivery_receipt(delivery_id, shelter_id):
    """
    Atomically:
    - Changes an in-transit delivery to delivered.
    - Decreases allocated_quantity for affected shelter requests.
    - Increases fulfilled_quantity for those requests.
    - Marks requests fulfilled when their full quantity is received.

    Only allocations belonging to the specified shelter are accepted.
    """

    delivery = deliveries_table.get_item(
        Key={"delivery_id": delivery_id},
        ConsistentRead=True,
    ).get("Item")

    if not delivery:
        raise ValueError("Delivery not found.")

    if delivery.get("status") != "in_transit":
        raise ValueError("Only in-transit deliveries can be confirmed.")

    mappings = _get_delivery_mappings_consistent(delivery_id)

    if not mappings:
        raise ValueError("This delivery has no allocations.")

    if len(mappings) > 49:
        raise ValueError("Delivery contains too many allocations.")

    request_totals = defaultdict(Decimal)
    request_records = {}

    for mapping in mappings:
        allocation_id = mapping["allocation_id"]

        allocation = allocations_table.get_item(
            Key={"allocation_id": allocation_id},
            ConsistentRead=True,
        ).get("Item")

        if not allocation:
            raise ValueError(
                f"Allocation {allocation_id} was not found."
            )

        if allocation.get("status") != "dispatched":
            raise ValueError(
                f"Allocation {allocation_id} has not been dispatched."
            )

        request_id = allocation["request_id"]
        quantity = to_decimal(allocation["quantity"])

        if quantity <= 0:
            raise ValueError("Allocation quantity must be positive.")

        shelter_request = requests_table.get_item(
            Key={"request_id": request_id},
            ConsistentRead=True,
        ).get("Item")

        if not shelter_request:
            raise ValueError(
                f"Shelter request {request_id} was not found."
            )

        if shelter_request.get("shelter_id") != shelter_id:
            raise ValueError(
                "This delivery contains a request belonging to another shelter."
            )

        if shelter_request.get("status") != "open":
            raise ValueError(
                f"Shelter request {request_id} is not open."
            )

        request_totals[request_id] += quantity
        request_records[request_id] = shelter_request

    now = timestamp()

    transaction_items = [
        {
            "Update": {
                "TableName": "Deliveries",
                "Key": serialize_item({
                    "delivery_id": delivery_id,
                }),
                "UpdateExpression": (
                    "SET #status = :delivered, "
                    "delivered_at = :now, "
                    "updated_at = :now"
                ),
                "ConditionExpression": "#status = :in_transit",
                "ExpressionAttributeNames": {
                    "#status": "status",
                },
                "ExpressionAttributeValues": serialize_values({
                    ":in_transit": "in_transit",
                    ":delivered": "delivered",
                    ":now": now,
                }),
            }
        }
    ]

    for request_id, received_quantity in request_totals.items():
        shelter_request = request_records[request_id]

        allocated = to_decimal(
            shelter_request["allocated_quantity"]
        )
        fulfilled = to_decimal(
            shelter_request["fulfilled_quantity"]
        )
        total_quantity = to_decimal(
            shelter_request["quantity"]
        )

        if allocated < received_quantity:
            raise ValueError(
                f"Insufficient allocated quantity for request {request_id}."
            )

        new_fulfilled = fulfilled + received_quantity

        if new_fulfilled > total_quantity:
            raise ValueError(
                f"Receipt would exceed the requested quantity for {request_id}."
            )

        new_status = (
            "fulfilled"
            if new_fulfilled >= total_quantity
            else "open"
        )

        transaction_items.append({
            "Update": {
                "TableName": "ShelterRequests",
                "Key": serialize_item({
                    "request_id": request_id,
                }),
                "UpdateExpression": (
                    "SET allocated_quantity = allocated_quantity - :received, "
                    "fulfilled_quantity = fulfilled_quantity + :received, "
                    "#status = :new_status"
                ),
                "ConditionExpression": (
                    "#status = :open "
                    "AND allocated_quantity = :old_allocated "
                    "AND fulfilled_quantity = :old_fulfilled "
                    "AND allocated_quantity >= :received"
                ),
                "ExpressionAttributeNames": {
                    "#status": "status",
                },
                "ExpressionAttributeValues": serialize_values({
                    ":received": received_quantity,
                    ":old_allocated": allocated,
                    ":old_fulfilled": fulfilled,
                    ":open": "open",
                    ":new_status": new_status,
                }),
            }
        })

    try:
        client.transact_write_items(
            TransactItems=transaction_items
        )

    except ClientError as error:
        error_code = error.response["Error"]["Code"]
        error_message = error.response["Error"].get("Message", "")

        if error_code == "TransactionCanceledException":
            raise ValueError(
                "Receipt confirmation could not be completed. "
                "The delivery or shelter requests may have changed. "
                "Please refresh and try again."
            ) from error

        if error_code == "ValidationException":
            raise RuntimeError(
                f"Invalid receipt transaction: {error_message}"
            ) from error

        raise

    return {
        "delivery_id": delivery_id,
        "status": "delivered",
        "delivered_at": now,
        "confirmed_requests": len(request_totals),
    }

def validate_delivery_for_shelter(delivery_id, shelter_id):
    delivery = deliveries_table.get_item(
        Key={"delivery_id": delivery_id},
        ConsistentRead=True,
    ).get("Item")

    if not delivery:
        raise ValueError("Delivery not found.")

    if delivery.get("status") != "in_transit":
        raise ValueError(
            "Only in-transit deliveries can receive a confirmation OTP."
        )

    mappings = _get_delivery_mappings_consistent(delivery_id)

    if not mappings:
        raise ValueError("This delivery has no allocations.")

    if len(mappings) > 49:
        raise ValueError("Delivery contains too many allocations.")

    for mapping in mappings:
        allocation = allocations_table.get_item(
            Key={"allocation_id": mapping["allocation_id"]},
            ConsistentRead=True,
        ).get("Item")

        if not allocation:
            raise ValueError("Delivery contains an invalid allocation.")

        if allocation.get("status") != "dispatched":
            raise ValueError("All delivery allocations must be dispatched.")

        shelter_request = requests_table.get_item(
            Key={"request_id": allocation["request_id"]},
            ConsistentRead=True,
        ).get("Item")

        if not shelter_request:
            raise ValueError("Delivery contains an invalid shelter request.")

        if shelter_request.get("shelter_id") != shelter_id:
            raise ValueError(
                "This delivery belongs to another shelter."
            )

        if shelter_request.get("status") != "open":
            raise ValueError(
                "A delivery contains a shelter request that is not open."
            )

    return delivery


def get_delivery_shelter_id(delivery_id):
    """
    Derives the destination shelter from the delivery's actual
    allocation mappings using strongly consistent reads.

    Every allocation must belong to the same shelter.
    """

    if not delivery_id:
        raise ValueError("Delivery ID is required.")

    delivery = deliveries_table.get_item(
        Key={"delivery_id": delivery_id},
        ConsistentRead=True,
    ).get("Item")

    if not delivery:
        raise ValueError("Delivery not found.")

    if delivery.get("status") != "in_transit":
        raise ValueError("Delivery must be in transit.")

    mappings = _get_delivery_mappings_consistent(delivery_id)

    if not mappings:
        raise ValueError("Delivery has no allocation mappings.")

    if len(mappings) > 49:
        raise ValueError("Delivery contains too many allocations.")

    shelter_id = None

    for mapping in mappings:
        allocation = allocations_table.get_item(
            Key={"allocation_id": mapping["allocation_id"]},
            ConsistentRead=True,
        ).get("Item")

        if not allocation:
            raise ValueError("Delivery allocation not found.")

        if allocation.get("status") != "dispatched":
            raise ValueError("All allocations must be dispatched.")

        shelter_request = requests_table.get_item(
            Key={"request_id": allocation["request_id"]},
            ConsistentRead=True,
        ).get("Item")

        if not shelter_request:
            raise ValueError("Shelter request not found.")

        if shelter_request.get("status") != "open":
            raise ValueError("All shelter requests must be open.")

        current_shelter_id = shelter_request.get("shelter_id")

        if not current_shelter_id:
            raise ValueError("Shelter request has no destination.")

        if shelter_id is None:
            shelter_id = current_shelter_id

        elif current_shelter_id != shelter_id:
            raise ValueError(
                "Delivery allocations belong to different shelters."
            )

    return shelter_id


# ALLOCATION-DELIVERY MAPPINGS

def get_allocation_delivery(allocation_id):
    """
    Gets the delivery mapping for an allocation.
    allocation_id is the table's primary key.
    """
    return get_record(
        allocation_deliveries_table,
        {"allocation_id": allocation_id},
    )


def create_allocation_delivery(mapping):
    """
    Creates a mapping only if the allocation has not
    already been attached to a delivery.
    """
    try:
        allocation_deliveries_table.put_item(
            Item=mapping,
            ConditionExpression="attribute_not_exists(allocation_id)",
        )
        return mapping

    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            raise ValueError(
                "This allocation is already assigned to a delivery."
            ) from error
        raise


def list_mappings_by_delivery(delivery_id):
    mappings = []
    last_key = None

    while True:
        query_args = {
            "IndexName": "DeliveryMappingsIndex",
            "KeyConditionExpression": Key("delivery_id").eq(delivery_id),
        }

        if last_key:
            query_args["ExclusiveStartKey"] = last_key

        response = allocation_deliveries_table.query(**query_args)

        mappings.extend(response.get("Items", []))
        last_key = response.get("LastEvaluatedKey")

        if not last_key:
            break

    return mappings


def list_mappings_by_allocation(allocation_id):
    mapping = get_allocation_delivery(allocation_id)
    return [mapping] if mapping else []


def get_delivery_allocations(delivery_id):
    mappings = list_mappings_by_delivery(delivery_id)
    allocations = []

    for mapping in mappings:
        allocation = get_allocation(mapping["allocation_id"])

        if allocation:
            allocations.append(allocation)

    return allocations

# ADMIN OPERATIONS

def admin_update_report_status(report_id, status):
    result = reports_table.get_item(
        Key={"report_id": report_id},
        ConsistentRead=True,
    )
    report = result.get("Item")

    if not report:
        return None

    current_status = report.get("status")

    allowed_transitions = {
        "pending": {"approved", "rejected"},
        "approved": {"resolved"},
    }

    if status not in allowed_transitions.get(current_status, set()):
        raise ValueError(
            f"Cannot change report status from '{current_status}' to '{status}'"
        )

    result = reports_table.update_item(
        Key={"report_id": report_id},
        UpdateExpression="SET #status = :status, status_updated_at = :now",
        ConditionExpression="#status = :current_status",
        ExpressionAttributeNames={
            "#status": "status",
        },
        ExpressionAttributeValues={
            ":status": status,
            ":current_status": current_status,
            ":now": timestamp(),
        },
        ReturnValues="ALL_NEW",
    )

    return result["Attributes"]


def set_user_active_status(user_id, is_active):
    result = users_table.get_item(
        Key={"user_id": user_id},
        ConsistentRead=True,
    )
    user = result.get("Item")

    if not user:
        return None

    current_status = user.get("is_active")

    if not isinstance(current_status, bool):
        raise ValueError("User has an invalid account status")

    result = users_table.update_item(
        Key={"user_id": user_id},
        UpdateExpression="SET is_active = :new_status",
        ConditionExpression="is_active = :current_status",
        ExpressionAttributeValues={
            ":new_status": is_active,
            ":current_status": current_status,
        },
        ReturnValues="ALL_NEW",
    )

    return result["Attributes"]


def list_all_deliveries():
    """Returns every delivery, handling DynamoDB scan pagination."""
    deliveries = []
    scan_kwargs = {}

    while True:
        result = deliveries_table.scan(**scan_kwargs)
        deliveries.extend(result.get("Items", []))

        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            break

        scan_kwargs["ExclusiveStartKey"] = last_key

    deliveries.sort(
        key=lambda item: item.get("created_at", ""),
        reverse=True,
    )

    return deliveries
