
from backend.auth.ownership import (
    verify_record_ownership,
    verify_role_ownership,
)


reporter = {
    "user_id": "USR-REPORTER-001",
    "role": "reporter",
}

own_report = {
    "report_id": "REP-1001",
    "reporter_id": "USR-REPORTER-001",
}

other_report = {
    "report_id": "REP-1002",
    "reporter_id": "USR-REPORTER-002",
}

# Own record
assert verify_record_ownership(
    reporter,
    own_report,
    "reporter_id",
)

print("Own record access: PASS")

# Another user's record
try:
    verify_record_ownership(
        reporter,
        other_report,
        "reporter_id",
    )
    print("ERROR: Unauthorized ownership accepted")
except PermissionError:
    print("Other user's record denied: PASS")

# Role and ownership together
assert verify_role_ownership(
    reporter,
    own_report,
    "reporter",
    "reporter_id",
)

print("Role + ownership check: PASS")

# Incorrect role
try:
    verify_role_ownership(
        reporter,
        own_report,
        "admin",
        "reporter_id",
    )
    print("ERROR: Incorrect role accepted")
except PermissionError:
    print("Incorrect role denied: PASS")

print("Ownership tests passed")
