
from backend.database.db_client import dynamodb


TABLES = [
    {
        "TableName": "Users",
        "KeySchema": [
            {"AttributeName": "user_id", "KeyType": "HASH"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "user_id", "AttributeType": "S"},
            {"AttributeName": "email", "AttributeType": "S"},
        ],
        "GlobalSecondaryIndexes": [
            {
                "IndexName": "EmailIndex",
                "KeySchema": [
                    {"AttributeName": "email", "KeyType": "HASH"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
    },
    {
        "TableName": "Shelters",
        "KeySchema": [
            {"AttributeName": "shelter_id", "KeyType": "HASH"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "shelter_id", "AttributeType": "S"},
            {"AttributeName": "owner_id", "AttributeType": "S"},
        ],
        "GlobalSecondaryIndexes": [
            {
                "IndexName": "ShelterOwnerIndex",
                "KeySchema": [
                    {"AttributeName": "owner_id", "KeyType": "HASH"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
    },
    {
        "TableName": "CollectionCentres",
        "KeySchema": [
            {"AttributeName": "centre_id", "KeyType": "HASH"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "centre_id", "AttributeType": "S"},
            {"AttributeName": "owner_id", "AttributeType": "S"},
        ],
        "GlobalSecondaryIndexes": [
            {
                "IndexName": "CentreOwnerIndex",
                "KeySchema": [
                    {"AttributeName": "owner_id", "KeyType": "HASH"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
    },
    {
        "TableName": "AssistanceReports",
        "KeySchema": [
            {"AttributeName": "report_id", "KeyType": "HASH"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "report_id", "AttributeType": "S"},
            {"AttributeName": "reporter_id", "AttributeType": "S"},
            {"AttributeName": "status", "AttributeType": "S"},
            {"AttributeName": "created_at", "AttributeType": "S"},
        ],
        "GlobalSecondaryIndexes": [
            {
                "IndexName": "ReporterReportsIndex",
                "KeySchema": [
                    {"AttributeName": "reporter_id", "KeyType": "HASH"},
                    {"AttributeName": "created_at", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
            {
                "IndexName": "ReportStatusIndex",
                "KeySchema": [
                    {"AttributeName": "status", "KeyType": "HASH"},
                    {"AttributeName": "created_at", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
    },
    {
        "TableName": "ShelterRequests",
        "KeySchema": [
            {"AttributeName": "request_id", "KeyType": "HASH"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "request_id", "AttributeType": "S"},
            {"AttributeName": "shelter_id", "AttributeType": "S"},
            {"AttributeName": "status", "AttributeType": "S"},
            {"AttributeName": "created_at", "AttributeType": "S"},
        ],
        "GlobalSecondaryIndexes": [
            {
                "IndexName": "ShelterRequestsIndex",
                "KeySchema": [
                    {"AttributeName": "shelter_id", "KeyType": "HASH"},
                    {"AttributeName": "created_at", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
            {
                "IndexName": "RequestStatusIndex",
                "KeySchema": [
                    {"AttributeName": "status", "KeyType": "HASH"},
                    {"AttributeName": "created_at", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
    },
    {
        "TableName": "Inventory",
        "KeySchema": [
            {"AttributeName": "inventory_id", "KeyType": "HASH"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "inventory_id", "AttributeType": "S"},
            {"AttributeName": "centre_id", "AttributeType": "S"},
            {"AttributeName": "item_name", "AttributeType": "S"},
        ],
        "GlobalSecondaryIndexes": [
            {
                "IndexName": "CentreInventoryIndex",
                "KeySchema": [
                    {"AttributeName": "centre_id", "KeyType": "HASH"},
                    {"AttributeName": "item_name", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
    },
    {
        "TableName": "Allocations",
        "KeySchema": [
            {"AttributeName": "allocation_id", "KeyType": "HASH"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "allocation_id", "AttributeType": "S"},
            {"AttributeName": "request_id", "AttributeType": "S"},
            {"AttributeName": "inventory_id", "AttributeType": "S"},
            {"AttributeName": "created_at", "AttributeType": "S"},
        ],
        "GlobalSecondaryIndexes": [
            {
                "IndexName": "RequestAllocationsIndex",
                "KeySchema": [
                    {"AttributeName": "request_id", "KeyType": "HASH"},
                    {"AttributeName": "created_at", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
            {
                "IndexName": "InventoryAllocationsIndex",
                "KeySchema": [
                    {"AttributeName": "inventory_id", "KeyType": "HASH"},
                    {"AttributeName": "created_at", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
    },
    {
        "TableName": "Deliveries",
        "KeySchema": [
            {"AttributeName": "delivery_id", "KeyType": "HASH"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "delivery_id", "AttributeType": "S"},
            {"AttributeName": "volunteer_id", "AttributeType": "S"},
            {"AttributeName": "status", "AttributeType": "S"},
            {"AttributeName": "created_at", "AttributeType": "S"},
        ],
        "GlobalSecondaryIndexes": [
            {
                "IndexName": "VolunteerDeliveriesIndex",
                "KeySchema": [
                    {"AttributeName": "volunteer_id", "KeyType": "HASH"},
                    {"AttributeName": "created_at", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
            {
                "IndexName": "DeliveryStatusIndex",
                "KeySchema": [
                    {"AttributeName": "status", "KeyType": "HASH"},
                    {"AttributeName": "created_at", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
    },
    {
        "TableName": "AllocationDeliveries",
        "KeySchema": [
            {"AttributeName": "allocation_id", "KeyType": "HASH"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "allocation_id", "AttributeType": "S"},
            {"AttributeName": "delivery_id", "AttributeType": "S"},
        ],
        "GlobalSecondaryIndexes": [
            {
                "IndexName": "DeliveryMappingsIndex",
                "KeySchema": [
                    {"AttributeName": "delivery_id", "KeyType": "HASH"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
    },
]


def create_tables():
    existingTables = set(
        dynamodb.meta.client.list_tables()["TableNames"]
    )

    for tableDefinition in TABLES:
        tableName = tableDefinition["TableName"]

        if tableName in existingTables:
            print(f"[EXISTS] {tableName}")
            continue

        print(f"[CREATING] {tableName}")

        dynamodb.create_table(
            **tableDefinition,
            BillingMode="PAY_PER_REQUEST",
        )

        dynamodb.Table(tableName).wait_until_exists()

        print(f"[CREATED] {tableName}")

    print("\nDatabase table setup complete.")


if __name__ == "__main__":
    create_tables()
