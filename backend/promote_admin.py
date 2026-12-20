
import boto3
from botocore.exceptions import ClientError

# Connect explicitly to DynamoDB Local
dynamodb = boto3.resource(
    "dynamodb",
    endpoint_url="http://localhost:8000",
    region_name="ap-south-1",
    aws_access_key_id="local",
    aws_secret_access_key="local",
)

users_table = dynamodb.Table("Users")

TARGET_EMAIL = "reporter@gmail.com"


def promote_user_to_admin():
    print(f"Searching for user: {TARGET_EMAIL}")

    matches = []
    scan_kwargs = {
        "FilterExpression": "#email = :email",
        "ExpressionAttributeNames": {
            "#email": "email",
        },
        "ExpressionAttributeValues": {
            ":email": TARGET_EMAIL,
        },
    }

    while True:
        result = users_table.scan(**scan_kwargs)
        matches.extend(result.get("Items", []))

        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            break

        scan_kwargs["ExclusiveStartKey"] = last_key

    if len(matches) == 0:
        print("ERROR: User not found.")
        return

    if len(matches) > 1:
        print("ERROR: Multiple matching accounts found. No changes made.")
        return

    user = matches[0]

    print("User found:")
    print(f"Name: {user.get('name')}")
    print(f"Email: {user.get('email')}")
    print(f"User ID: {user.get('user_id')}")
    print(f"Current role: {user.get('role')}")

    if user.get("role") == "admin":
        print("This user is already an admin.")
        return

    # Update only the role field.
    users_table.update_item(
        Key={
            "user_id": user["user_id"],
        },
        UpdateExpression="SET #role = :role",
        ExpressionAttributeNames={
            "#role": "role",
        },
        ExpressionAttributeValues={
            ":role": "admin",
        },
    )

    print("\nSUCCESS: User role updated to admin.")
    print("Password and all other account fields remain unchanged.")


if __name__ == "__main__":
    try:
        promote_user_to_admin()
    except ClientError as exc:
        print(f"DynamoDB error: {exc}")
