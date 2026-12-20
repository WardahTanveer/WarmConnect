from urllib.parse import urlparse

from backend.database.db_client import client, DYNAMODB_ENDPOINT
from backend.database.schema.tables import create_tables


WARMCONNECT_TABLES = [
    "Users",
    "Shelters",
    "CollectionCentres",
    "AssistanceReports",
    "ShelterRequests",
    "Inventory",
    "Allocations",
    "Deliveries",
    "AllocationDeliveries",
]


def validate_endpoint():
    parsed = urlparse(DYNAMODB_ENDPOINT)

    if parsed.scheme != "http" or parsed.hostname not in {
        "localhost",
        "127.0.0.1",
        "::1",
    }:
        raise RuntimeError(
            "Refusing to reset database: endpoint is not local.\n"
            f"Configured endpoint: {DYNAMODB_ENDPOINT}"
        )


def delete_old_tables():
    print("\n========== DELETING OLD TABLES ==========\n")

    existingTables = set(client.list_tables()["TableNames"])

    for tableName in WARMCONNECT_TABLES:
        if tableName not in existingTables:
            print(f"[NOT FOUND] {tableName}")
            continue

        print(f"[DELETING] {tableName}")

        client.delete_table(TableName=tableName)

        client.get_waiter("table_not_exists").wait(
            TableName=tableName
        )

        print(f"[DELETED] {tableName}")


def reset_database():
    validate_endpoint()

    print("WarmConnect database reset")
    print("Endpoint:", DYNAMODB_ENDPOINT)
    print("\nThe following tables will be deleted:")

    for tableName in WARMCONNECT_TABLES:
        print("-", tableName)

    print("\nAll records inside these tables will be permanently deleted.")
    print("Other DynamoDB tables will not be touched.")

    confirmation = input(
        '\nType "RESET WARMCONNECT" to continue: '
    )

    if confirmation != "RESET WARMCONNECT":
        print("\nReset cancelled.")
        return

    delete_old_tables()

    print("\n========== CREATING NEW SCHEMA ==========\n")

    create_tables()

    print("\n========== RESET COMPLETE ==========")
    print("WarmConnect now has the new database schema.")


if __name__ == "__main__":
    reset_database()
