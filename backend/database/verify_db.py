
from backend.database.db_client import dynamodb


TABLES = [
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


def verify_database():
    print("\n========== WARMCONNECT DATABASE VERIFICATION ==========\n")

    for table_name in TABLES:
        table = dynamodb.Table(table_name)
        response = table.scan()

        print(f"Table: {table_name}")
        print(f"Stored records: {response['Count']}")

        for item in response["Items"]:
            print(f"  - {item}")

        print("-" * 55)

    print("\nDatabase verification completed!")


if __name__ == "__main__":
    verify_database()
