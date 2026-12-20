
from datetime import datetime, timezone
from decimal import Decimal

from backend.database.db_client import dynamodb
from backend.auth.password_utils import hash_password


DEMO_PASSWORD = "WarmConnectDemo2026!"

now = datetime.now(timezone.utc).isoformat()

usersTable = dynamodb.Table("Users")
sheltersTable = dynamodb.Table("Shelters")
centresTable = dynamodb.Table("CollectionCentres")
reportsTable = dynamodb.Table("AssistanceReports")
requestsTable = dynamodb.Table("ShelterRequests")
inventoryTable = dynamodb.Table("Inventory")
allocationsTable = dynamodb.Table("Allocations")
deliveriesTable = dynamodb.Table("Deliveries")
mappingsTable = dynamodb.Table("AllocationDeliveries")


def seedRecord(table, record, primaryKey):
    try:
        table.put_item(
            Item=record,
            ConditionExpression="attribute_not_exists(#pk)",
            ExpressionAttributeNames={"#pk": primaryKey},
        )
        print(f"[INSERTED] {table.name}: {record[primaryKey]}")

    except Exception as error:
        if "ConditionalCheckFailedException" in str(error):
            print(f"[EXISTS] {table.name}: {record[primaryKey]}")
        else:
            raise


def seedTable(table, records, primaryKey):
    for record in records:
        seedRecord(table, record, primaryKey)


def main():
    print("\n========== WARMCONNECT DEMO SEED ==========\n")

    passwordHash = hash_password(DEMO_PASSWORD)

    # --------------------------------------------------
    # USERS
    # --------------------------------------------------

    users = [
        {
            "user_id": "USR-RICH-REPORTER-001",
            "name": "Demo Reporter",
            "email": "rich.reporter@warmconnect.demo",
            "password_hash": passwordHash,
            "role": "reporter",
            "is_active": True,
            "phone": "+910000000001",
            "created_at": now,
        },
        {
            "user_id": "USR-RICH-SHELTER-001",
            "name": "Demo Shelter One Manager",
            "email": "rich.shelter1@warmconnect.demo",
            "password_hash": passwordHash,
            "role": "shelter",
            "is_active": True,
            "phone": "+910000000002",
            "created_at": now,
        },
        {
            "user_id": "USR-RICH-SHELTER-002",
            "name": "Demo Shelter Two Manager",
            "email": "rich.shelter2@warmconnect.demo",
            "password_hash": passwordHash,
            "role": "shelter",
            "is_active": True,
            "phone": "+910000000003",
            "created_at": now,
        },
        {
            "user_id": "USR-RICH-CENTRE-001",
            "name": "Demo Centre One Manager",
            "email": "rich.centre1@warmconnect.demo",
            "password_hash": passwordHash,
            "role": "collection_centre",
            "is_active": True,
            "phone": "+910000000004",
            "created_at": now,
        },
        {
            "user_id": "USR-RICH-CENTRE-002",
            "name": "Demo Centre Two Manager",
            "email": "rich.centre2@warmconnect.demo",
            "password_hash": passwordHash,
            "role": "collection_centre",
            "is_active": True,
            "phone": "+910000000005",
            "created_at": now,
        },
        {
            "user_id": "USR-RICH-VOLUNTEER-001",
            "name": "Demo Volunteer One",
            "email": "rich.volunteer1@warmconnect.demo",
            "password_hash": passwordHash,
            "role": "volunteer",
            "is_active": True,
            "phone": "+910000000006",
            "created_at": now,
        },
        {
            "user_id": "USR-RICH-VOLUNTEER-002",
            "name": "Demo Volunteer Two",
            "email": "rich.volunteer2@warmconnect.demo",
            "password_hash": passwordHash,
            "role": "volunteer",
            "is_active": True,
            "phone": "+910000000007",
            "created_at": now,
        },
    ]

    seedTable(usersTable, users, "user_id")

    # --------------------------------------------------
    # SHELTERS
    # --------------------------------------------------

    shelters = [
        {
            "shelter_id": "SHL-RICH-001",
            "name": "Hope Community Shelter",
            "owner_id": "USR-RICH-SHELTER-001",
            "address": "Jamia Nagar, New Delhi",
            "latitude": Decimal("28.5620"),
            "longitude": Decimal("77.2850"),
            "created_at": now,
        },
        {
            "shelter_id": "SHL-RICH-002",
            "name": "Helping Hands Shelter",
            "owner_id": "USR-RICH-SHELTER-002",
            "address": "Shaheen Bagh, New Delhi",
            "latitude": Decimal("28.5450"),
            "longitude": Decimal("77.3000"),
            "created_at": now,
        },
    ]

    seedTable(sheltersTable, shelters, "shelter_id")

    # --------------------------------------------------
    # COLLECTION CENTRES
    # --------------------------------------------------

    centres = [
        {
            "centre_id": "CTR-RICH-001",
            "name": "Community Collection Centre One",
            "owner_id": "USR-RICH-CENTRE-001",
            "address": "Okhla, New Delhi",
            "latitude": Decimal("28.5350"),
            "longitude": Decimal("77.2760"),
            "created_at": now,
        },
        {
            "centre_id": "CTR-RICH-002",
            "name": "Community Collection Centre Two",
            "owner_id": "USR-RICH-CENTRE-002",
            "address": "Batla House, New Delhi",
            "latitude": Decimal("28.5610"),
            "longitude": Decimal("77.2850"),
            "created_at": now,
        },
    ]

    seedTable(centresTable, centres, "centre_id")

    # --------------------------------------------------
    # ASSISTANCE REPORTS
    # --------------------------------------------------

    reports = [
        {
            "report_id": "REP-RICH-001",
            "reporter_id": "USR-RICH-REPORTER-001",
            "category": "clothing",
            "description": "Several families need warm clothing for the winter.",
            "address": "Jamia Nagar, New Delhi",
            "latitude": Decimal("28.5620"),
            "longitude": Decimal("77.2850"),
            "urgency": "high",
            "status": "approved",
            "created_at": now,
            "status_updated_at": now,
        },
        {
            "report_id": "REP-RICH-002",
            "reporter_id": "USR-RICH-REPORTER-001",
            "category": "food",
            "description": "A community needs food supplies for the coming days.",
            "address": "Shaheen Bagh, New Delhi",
            "latitude": Decimal("28.5450"),
            "longitude": Decimal("77.3000"),
            "urgency": "high",
            "status": "pending",
            "created_at": now,
            "status_updated_at": now,
        },
        {
            "report_id": "REP-RICH-003",
            "reporter_id": "USR-RICH-REPORTER-001",
            "category": "bedding",
            "description": "Blankets and bedding are needed for families.",
            "address": "Okhla, New Delhi",
            "latitude": Decimal("28.5350"),
            "longitude": Decimal("77.2760"),
            "urgency": "medium",
            "status": "resolved",
            "created_at": now,
            "status_updated_at": now,
        },
        {
            "report_id": "REP-RICH-004",
            "reporter_id": "USR-RICH-REPORTER-001",
            "category": "medical",
            "description": "A request for medical supplies that requires review.",
            "address": "Batla House, New Delhi",
            "latitude": Decimal("28.5610"),
            "longitude": Decimal("77.2850"),
            "urgency": "medium",
            "status": "rejected",
            "created_at": now,
            "status_updated_at": now,
        },
    ]

    seedTable(reportsTable, reports, "report_id")

    # --------------------------------------------------
    # SHELTER REQUESTS
    # --------------------------------------------------

    requests = [
        {
            "request_id": "REQ-RICH-001",
            "shelter_id": "SHL-RICH-001",
            "source_report_id": "REP-RICH-001",
            "item_name": "Winter Jackets",
            "category": "clothing",
            "quantity": 10,
            "allocated_quantity": 10,
            "fulfilled_quantity": 0,
            "urgency": "high",
            "address": "Jamia Nagar, New Delhi",
            "latitude": Decimal("28.5620"),
            "longitude": Decimal("77.2850"),
            "status": "open",
            "created_at": now,
        },
        {
            "request_id": "REQ-RICH-002",
            "shelter_id": "SHL-RICH-001",
            "item_name": "Blankets",
            "category": "bedding",
            "quantity": 8,
            "allocated_quantity": 8,
            "fulfilled_quantity": 0,
            "urgency": "high",
            "address": "Jamia Nagar, New Delhi",
            "latitude": Decimal("28.5620"),
            "longitude": Decimal("77.2850"),
            "status": "open",
            "created_at": now,
        },
        {
            "request_id": "REQ-RICH-003",
            "shelter_id": "SHL-RICH-001",
            "item_name": "Rice Bags",
            "category": "food",
            "quantity": 12,
            "allocated_quantity": 12,
            "fulfilled_quantity": 0,
            "urgency": "medium",
            "address": "Jamia Nagar, New Delhi",
            "latitude": Decimal("28.5620"),
            "longitude": Decimal("77.2850"),
            "status": "open",
            "created_at": now,
        },
        {
            "request_id": "REQ-RICH-004",
            "shelter_id": "SHL-RICH-002",
            "item_name": "Winter Jackets",
            "category": "clothing",
            "quantity": 10,
            "allocated_quantity": 10,
            "fulfilled_quantity": 0,
            "urgency": "high",
            "address": "Shaheen Bagh, New Delhi",
            "latitude": Decimal("28.5450"),
            "longitude": Decimal("77.3000"),
            "status": "open",
            "created_at": now,
        },
        {
            "request_id": "REQ-RICH-005",
            "shelter_id": "SHL-RICH-002",
            "item_name": "Blankets",
            "category": "bedding",
            "quantity": 8,
            "allocated_quantity": 8,
            "fulfilled_quantity": 0,
            "urgency": "medium",
            "address": "Shaheen Bagh, New Delhi",
            "latitude": Decimal("28.5450"),
            "longitude": Decimal("77.3000"),
            "status": "open",
            "created_at": now,
        },
        {
            "request_id": "REQ-RICH-006",
            "shelter_id": "SHL-RICH-002",
            "item_name": "Rice Bags",
            "category": "food",
            "quantity": 12,
            "allocated_quantity": 12,
            "fulfilled_quantity": 0,
            "urgency": "medium",
            "address": "Shaheen Bagh, New Delhi",
            "latitude": Decimal("28.5450"),
            "longitude": Decimal("77.3000"),
            "status": "open",
            "created_at": now,
        },
    ]

    seedTable(requestsTable, requests, "request_id")

    # --------------------------------------------------
    # INVENTORY
    # --------------------------------------------------

    inventory = [
        {
            "inventory_id": "INV-RICH-001",
            "centre_id": "CTR-RICH-001",
            "item_name": "Winter Jackets",
            "category": "clothing",
            "condition": "new",
            "quantity": 20,
            "allocated_quantity": 10,
            "dispatched_quantity": 0,
            "address": "Okhla, New Delhi",
            "latitude": Decimal("28.5350"),
            "longitude": Decimal("77.2760"),
            "created_at": now,
            "updated_at": now,
        },
        {
            "inventory_id": "INV-RICH-002",
            "centre_id": "CTR-RICH-001",
            "item_name": "Blankets",
            "category": "bedding",
            "condition": "new",
            "quantity": 20,
            "allocated_quantity": 8,
            "dispatched_quantity": 0,
            "address": "Okhla, New Delhi",
            "latitude": Decimal("28.5350"),
            "longitude": Decimal("77.2760"),
            "created_at": now,
            "updated_at": now,
        },
        {
            "inventory_id": "INV-RICH-003",
            "centre_id": "CTR-RICH-001",
            "item_name": "Rice Bags",
            "category": "food",
            "condition": "new",
            "quantity": 25,
            "allocated_quantity": 12,
            "dispatched_quantity": 0,
            "address": "Okhla, New Delhi",
            "latitude": Decimal("28.5350"),
            "longitude": Decimal("77.2760"),
            "created_at": now,
            "updated_at": now,
        },
        {
            "inventory_id": "INV-RICH-004",
            "centre_id": "CTR-RICH-002",
            "item_name": "Winter Jackets",
            "category": "clothing",
            "condition": "new",
            "quantity": 20,
            "allocated_quantity": 10,
            "dispatched_quantity": 0,
            "address": "Batla House, New Delhi",
            "latitude": Decimal("28.5610"),
            "longitude": Decimal("77.2850"),
            "created_at": now,
            "updated_at": now,
        },
        {
            "inventory_id": "INV-RICH-005",
            "centre_id": "CTR-RICH-002",
            "item_name": "Blankets",
            "category": "bedding",
            "condition": "new",
            "quantity": 20,
            "allocated_quantity": 8,
            "dispatched_quantity": 0,
            "address": "Batla House, New Delhi",
            "latitude": Decimal("28.5610"),
            "longitude": Decimal("77.2850"),
            "created_at": now,
            "updated_at": now,
        },
        {
            "inventory_id": "INV-RICH-006",
            "centre_id": "CTR-RICH-002",
            "item_name": "Rice Bags",
            "category": "food",
            "condition": "new",
            "quantity": 25,
            "allocated_quantity": 12,
            "dispatched_quantity": 0,
            "address": "Batla House, New Delhi",
            "latitude": Decimal("28.5610"),
            "longitude": Decimal("77.2850"),
            "created_at": now,
            "updated_at": now,
        },
    ]

    seedTable(inventoryTable, inventory, "inventory_id")

    # --------------------------------------------------
    # ALLOCATIONS
    # --------------------------------------------------

    allocations = [
        {
            "allocation_id": "ALC-RICH-001",
            "request_id": "REQ-RICH-001",
            "inventory_id": "INV-RICH-001",
            "quantity": 10,
            "status": "reserved",
            "created_at": now,
        },
        {
            "allocation_id": "ALC-RICH-002",
            "request_id": "REQ-RICH-002",
            "inventory_id": "INV-RICH-002",
            "quantity": 8,
            "status": "reserved",
            "created_at": now,
        },
        {
            "allocation_id": "ALC-RICH-003",
            "request_id": "REQ-RICH-003",
            "inventory_id": "INV-RICH-003",
            "quantity": 12,
            "status": "reserved",
            "created_at": now,
        },
        {
            "allocation_id": "ALC-RICH-004",
            "request_id": "REQ-RICH-004",
            "inventory_id": "INV-RICH-004",
            "quantity": 10,
            "status": "reserved",
            "created_at": now,
        },
        {
            "allocation_id": "ALC-RICH-005",
            "request_id": "REQ-RICH-005",
            "inventory_id": "INV-RICH-005",
            "quantity": 8,
            "status": "reserved",
            "created_at": now,
        },
        {
            "allocation_id": "ALC-RICH-006",
            "request_id": "REQ-RICH-006",
            "inventory_id": "INV-RICH-006",
            "quantity": 12,
            "status": "reserved",
            "created_at": now,
        },
    ]

    seedTable(allocationsTable, allocations, "allocation_id")

    # --------------------------------------------------
    # DELIVERIES
    # Each delivery groups three allocations from one
    # centre to one shelter.
    # --------------------------------------------------

    deliveries = [
        {
            "delivery_id": "DLV-RICH-001",
            "status": "available",
            "created_at": now,
            "updated_at": now,
        },
        {
            "delivery_id": "DLV-RICH-002",
            "status": "claimed",
            "volunteer_id": "USR-RICH-VOLUNTEER-001",
            "claimed_at": now,
            "created_at": now,
            "updated_at": now,
        },
    ]

    seedTable(deliveriesTable, deliveries, "delivery_id")


    # --------------------------------------------------
    # ALLOCATION-DELIVERY MAPPINGS
    # allocation_id is the primary key.
    # --------------------------------------------------

    mappings = [
        {
            "allocation_id": "ALC-RICH-001",
            "delivery_id": "DLV-RICH-001",
            "created_at": now,
        },
        {
            "allocation_id": "ALC-RICH-002",
            "delivery_id": "DLV-RICH-001",
            "created_at": now,
        },
        {
            "allocation_id": "ALC-RICH-003",
            "delivery_id": "DLV-RICH-001",
            "created_at": now,
        },
        {
            "allocation_id": "ALC-RICH-004",
            "delivery_id": "DLV-RICH-002",
            "created_at": now,
        },
        {
            "allocation_id": "ALC-RICH-005",
            "delivery_id": "DLV-RICH-002",
            "created_at": now,
        },
        {
            "allocation_id": "ALC-RICH-006",
            "delivery_id": "DLV-RICH-002",
            "created_at": now,
        },
    ]

    seedTable(mappingsTable, mappings, "allocation_id")

    print("\n========== SEED COMPLETE ==========")
    print(f"Demo password for all seeded users: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
