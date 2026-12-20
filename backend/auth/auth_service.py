
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

from backend.database.db_client import dynamodb, client
from backend.database.repositories import get_user_by_email
from backend.auth.password_utils import hash_password, verify_password
from backend.auth.token_utils import create_access_token


users_table = dynamodb.Table("Users")
serializer = TypeSerializer()

ALLOWED_ROLES = {
    "reporter",
    "shelter",
    "collection_centre",
    "volunteer",
}


def serialize_item(item):
    return {
        key: serializer.serialize(value)
        for key, value in item.items()
    }


def validate_coordinates(latitude, longitude):
    try:
        latitude = Decimal(str(latitude))
        longitude = Decimal(str(longitude))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Valid latitude and longitude are required")

    if not latitude.is_finite() or not longitude.is_finite():
        raise ValueError("Coordinates must be finite numbers")

    if not -90 <= latitude <= 90:
        raise ValueError("Latitude must be between -90 and 90")

    if not -180 <= longitude <= 180:
        raise ValueError("Longitude must be between -180 and 180")

    return latitude, longitude


def register_user(
    name: str,
    email: str,
    password: str,
    role: str,
    phone: str,
    organization_name: str = "",
    address: str = "",
    latitude=None,
    longitude=None,
):
    if not all(
        isinstance(value, str)
        for value in [name, email, password, role, phone]
    ):
        raise ValueError("Registration fields must be valid strings")

    name = name.strip()
    email = email.strip().lower()
    role = role.strip().lower()
    phone = phone.strip()

    if len(name) < 2:
        raise ValueError("Please enter your full name")

    if not email or "@" not in email:
        raise ValueError("Invalid email address")

    email_parts = email.split("@")

    if len(email_parts) != 2 or not email_parts[0] or "." not in email_parts[1]:
        raise ValueError("Invalid email address")

    if not phone:
        raise ValueError("Phone number is required")

    phone_digits = "".join(
        character for character in phone
        if character.isdigit()
    )

    if len(phone_digits) < 7 or len(phone_digits) > 15:
        raise ValueError("Please enter a valid phone number")

    if role not in ALLOWED_ROLES:
        raise ValueError("Invalid registration role")

    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters")

    organization_name = (
        organization_name.strip()
        if isinstance(organization_name, str)
        else ""
    )

    address = address.strip() if isinstance(address, str) else ""

    latitude_value = None
    longitude_value = None

    if role in {"shelter", "collection_centre"}:
        if len(organization_name) < 2:
            raise ValueError("Organization name is required")

        if not address:
            raise ValueError("Organization address is required")

        latitude_value, longitude_value = validate_coordinates(
            latitude,
            longitude,
        )

    if get_user_by_email(email):
        raise ValueError("Email is already registered")

    now = datetime.now(timezone.utc).isoformat()
    user_id = f"USR-{uuid4().hex[:12].upper()}"

    user = {
        "user_id": user_id,
        "name": name,
        "email": email,
        "password_hash": hash_password(password),
        "role": role,
        "phone": phone,
        "is_active": True,
        "created_at": now,
    }

    transaction_items = [
        {
            "Put": {
                "TableName": "Users",
                "Item": serialize_item(user),
                "ConditionExpression": "attribute_not_exists(user_id)",
            }
        }
    ]

    if role == "shelter":
        organization = {
            "shelter_id": f"SHL-{uuid4().hex[:12].upper()}",
            "name": organization_name,
            "owner_id": user_id,
            "address": address,
            "latitude": latitude_value,
            "longitude": longitude_value,
            "created_at": now,
        }

        transaction_items.append({
            "Put": {
                "TableName": "Shelters",
                "Item": serialize_item(organization),
                "ConditionExpression": "attribute_not_exists(shelter_id)",
            }
        })

    elif role == "collection_centre":
        organization = {
            "centre_id": f"CTR-{uuid4().hex[:12].upper()}",
            "name": organization_name,
            "owner_id": user_id,
            "address": address,
            "latitude": latitude_value,
            "longitude": longitude_value,
            "created_at": now,
        }

        transaction_items.append({
            "Put": {
                "TableName": "CollectionCentres",
                "Item": serialize_item(organization),
                "ConditionExpression": "attribute_not_exists(centre_id)",
            }
        })

    try:
        client.transact_write_items(
            TransactItems=transaction_items,
        )
    except ClientError as error:
        if error.response["Error"]["Code"] == "TransactionCanceledException":
            raise ValueError(
                "Registration could not be completed. Please try again."
            ) from error
        raise

    return {
        "user_id": user_id,
        "name": name,
        "email": email,
        "phone": phone,
        "role": role,
        "is_active": True,
        "created_at": now,
    }


def login_user(email: str, password: str):
    if not isinstance(email, str) or not isinstance(password, str):
        raise ValueError("Email and password are required")

    email = email.strip().lower()

    if not email or not password:
        raise ValueError("Email and password are required")

    user = get_user_by_email(email)

    if not user:
        raise ValueError("Invalid email or password")

    password_hash = user.get("password_hash")

    if not password_hash or not verify_password(password, password_hash):
        raise ValueError("Invalid email or password")

    if user.get("is_active") is not True:
        raise ValueError("This account is inactive. Please contact support.")

    token = create_access_token(
        user_id=user["user_id"],
        role=user["role"],
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "user_id": user["user_id"],
            "name": user["name"],
            "email": user["email"],
            "phone": user.get("phone", ""),
            "role": user["role"],
            "is_active": user["is_active"],
            "created_at": user.get("created_at"),
        },
    }
