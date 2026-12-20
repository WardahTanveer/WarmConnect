# Run this in powershell before testing:
# $env:WARMCONNECT_JWT_SECRET = python -c "import secrets; print(secrets.token_urlsafe(48))"

from uuid import uuid4

from backend.auth.auth_service import register_user, login_user
from backend.auth.authorization import get_authenticated_user
from backend.auth.protected import protect_endpoint
from backend.database.db_client import dynamodb


users_table = dynamodb.Table("Users")

test_email = f"security-{uuid4().hex[:8]}@warmconnect.demo"
test_password = "WarmConnect@123"

user = None


def expect_exception(function, exception_type, label):
    try:
        function()
    except exception_type:
        print(f"{label}: PASS")
    else:
        raise AssertionError(
            f"{label}: expected {exception_type.__name__}"
        )


try:
    # 1. Registration
    user = register_user(
        name="Security Test User",
        email=test_email,
        password=test_password,
        role="reporter",
        phone="+919876543210",
    )
    print("Registration: PASS")

    assert user["is_active"] is True
    print("Account active by default: PASS")

    # 2. Duplicate registration
    expect_exception(
        lambda: register_user(
            name="Duplicate User",
            email=test_email,
            password=test_password,
            role="reporter",
            phone="+919876543211",
        ),
        ValueError,
        "Duplicate email rejection",
    )

    # 3. Invalid credentials
    expect_exception(
        lambda: login_user(test_email, "WrongPassword123"),
        ValueError,
        "Invalid password rejection",
    )

    expect_exception(
        lambda: login_user(
            "unknown@warmconnect.demo",
            test_password,
        ),
        ValueError,
        "Unknown email rejection",
    )

    # 4. Public admin registration
    expect_exception(
        lambda: register_user(
            name="Unauthorized Admin",
            email=f"admin-{uuid4().hex[:8]}@warmconnect.demo",
            password=test_password,
            role="admin",
            phone="+919876543212",
        ),
        ValueError,
        "Admin self-registration rejection",
    )

    # 5. Successful login
    login_result = login_user(test_email, test_password)
    token = login_result["access_token"]
    print("Login and token generation: PASS")

    # 6. Authenticated endpoint access
    headers = {
        "Authorization": f"Bearer {token}"
    }

    authenticated_user = protect_endpoint(headers)

    assert authenticated_user["user_id"] == user["user_id"]
    print("Authenticated endpoint access: PASS")

    # 7. Role-based access
    protect_endpoint(
        headers,
        allowed_roles=["reporter"],
    )
    print("Allowed role access: PASS")

    expect_exception(
        lambda: protect_endpoint(
            headers,
            allowed_roles=["admin"],
        ),
        PermissionError,
        "Wrong role rejection",
    )

    # 8. Missing token
    expect_exception(
        lambda: protect_endpoint({}),
        PermissionError,
        "Missing token rejection",
    )

    # 9. Deactivate the test account
    users_table.update_item(
        Key={"user_id": user["user_id"]},
        UpdateExpression="SET is_active = :inactive",
        ExpressionAttributeValues={
            ":inactive": False,
        },
    )
    print("Account deactivation: PASS")

    # 10. Inactive account cannot log in
    expect_exception(
        lambda: login_user(test_email, test_password),
        ValueError,
        "Inactive account login rejection",
    )

    # 11. Previously issued token must also be rejected
    expect_exception(
        lambda: get_authenticated_user(token),
        PermissionError,
        "Previously issued token revocation",
    )

    print("\nAll authentication tests passed.")

finally:
    if user:
        users_table.delete_item(
            Key={"user_id": user["user_id"]}
        )
        print("Temporary test user cleaned up.")
