
def verify_record_ownership(
    user: dict,
    record: dict,
    owner_field: str,
):
    """
    Ensure the authenticated user owns the requested record.
    """

    if not user or not record:
        raise PermissionError("User or record not found")

    user_id = user.get("user_id")
    owner_id = record.get(owner_field)

    if not user_id or not owner_id:
        raise PermissionError("Ownership information is missing")

    if user_id != owner_id:
        raise PermissionError("Access denied: record belongs to another user")

    return True


def verify_role_ownership(
    user: dict,
    record: dict,
    required_role: str,
    owner_field: str,
):
    """
    Validate both user role and record ownership.
    """

    if user.get("role") != required_role:
        raise PermissionError("Access denied: incorrect user role")

    return verify_record_ownership(
        user,
        record,
        owner_field,
    )
