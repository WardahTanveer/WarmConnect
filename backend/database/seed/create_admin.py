
import sys
from pathlib import Path

# Add project root to Python's import path.
projectRoot = Path(__file__).resolve().parents[3]
if str(projectRoot) not in sys.path:
    sys.path.insert(0, str(projectRoot))

from datetime import datetime, timezone
from getpass import getpass
from uuid import uuid4

from boto3.dynamodb.conditions import Attr

from backend.database.db_client import dynamodb
from backend.auth.password_utils import hash_password


usersTable = dynamodb.Table("Users")


def createAdmin():
    print("\n========== CREATE ADMIN ==========\n")

    name = input("Admin name: ").strip()
    email = input("Admin email: ").strip().lower()
    phone = input("Admin phone: ").strip()

    if not name or not email or not phone:
        print("Name, email and phone are required.")
        return

    response = usersTable.scan(
        FilterExpression=Attr("email").eq(email),
        ProjectionExpression="user_id, email, #role",
        ExpressionAttributeNames={"#role": "role"},
    )

    if response.get("Items"):
        print("An account with this email already exists.")
        return

    password = getpass("Admin password: ")
    confirmPassword = getpass("Confirm password: ")

    if not password:
        print("Password cannot be empty.")
        return

    if password != confirmPassword:
        print("Passwords do not match.")
        return

    admin = {
        "user_id": f"ADM-{uuid4().hex[:12].upper()}",
        "name": name,
        "email": email,
        "password_hash": hash_password(password),
        "role": "admin",
        "is_active": True,
        "phone": phone,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        usersTable.put_item(
            Item=admin,
            ConditionExpression="attribute_not_exists(user_id)",
        )

        print("\nAdmin account created successfully!")
        print(f"User ID: {admin['user_id']}")
        print(f"Email: {email}")

    except Exception as error:
        print("\nFailed to create admin account:", str(error))


if __name__ == "__main__":
    createAdmin()
