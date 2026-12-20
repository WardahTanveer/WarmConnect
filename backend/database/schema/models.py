
from decimal import Decimal
from typing import Literal, NotRequired, TypedDict

Quantity = int | Decimal
Coordinate = int | Decimal

UserRole = Literal[
    "reporter",
    "shelter",
    "collection_centre",
    "volunteer",
    "admin",
]

ReportStatus = Literal[
    "pending",
    "approved",
    "rejected",
    "resolved",
]

RequestStatus = Literal[
    "open",
    "fulfilled",
]

UrgencyLevel = Literal[
    "low",
    "normal",
    "medium",
    "high",
    "critical",
]
ReportUrgency = UrgencyLevel
RequestUrgency = UrgencyLevel

AllocationStatus = Literal[
    "reserved",
    "dispatched",
]

DeliveryStatus = Literal[
    "available",
    "claimed",
    "picked_up",
    "in_transit",
    "delivered",
]


# --------------------------------------------------
# USERS
# --------------------------------------------------

class User(TypedDict):
    user_id: str
    name: str
    email: str
    password_hash: str
    role: UserRole
    created_at: str
    phone: str
    is_active: bool


# --------------------------------------------------
# SHELTERS
# --------------------------------------------------

class Shelter(TypedDict):
    shelter_id: str
    name: str
    owner_id: str
    address: str
    latitude: Coordinate
    longitude: Coordinate
    created_at: str


# --------------------------------------------------
# COLLECTION CENTRES
# --------------------------------------------------

class CollectionCentre(TypedDict):
    centre_id: str
    name: str
    owner_id: str
    address: str
    latitude: Coordinate
    longitude: Coordinate
    created_at: str


# --------------------------------------------------
# ASSISTANCE REPORTS
# --------------------------------------------------

class AssistanceReport(TypedDict):
    report_id: str
    reporter_id: str
    category: str
    description: str
    address: str
    latitude: Coordinate
    longitude: Coordinate
    urgency: ReportUrgency
    status: ReportStatus
    created_at: str
    status_updated_at: str


# --------------------------------------------------
# SHELTER REQUESTS
# --------------------------------------------------

class ShelterRequest(TypedDict):
    request_id: str
    shelter_id: str
    item_name: str
    category: str
    quantity: Quantity
    allocated_quantity: Quantity
    fulfilled_quantity: Quantity
    urgency: RequestUrgency
    address: str
    latitude: Coordinate
    longitude: Coordinate
    status: RequestStatus
    created_at: str
    source_report_id: NotRequired[str | None]


# --------------------------------------------------
# INVENTORY
# --------------------------------------------------

class InventoryItem(TypedDict):
    inventory_id: str
    centre_id: str
    item_name: str
    category: str
    condition: str
    quantity: Quantity
    allocated_quantity: Quantity
    dispatched_quantity: Quantity
    address: str
    latitude: Coordinate
    longitude: Coordinate
    created_at: str
    updated_at: str


# --------------------------------------------------
# ALLOCATIONS
# --------------------------------------------------

class Allocation(TypedDict):
    allocation_id: str
    request_id: str
    inventory_id: str
    quantity: Quantity
    status: AllocationStatus
    created_at: str
    dispatched_at: NotRequired[str]


# --------------------------------------------------
# DELIVERIES
# --------------------------------------------------

class Delivery(TypedDict):
    delivery_id: str
    status: DeliveryStatus
    created_at: str
    updated_at: str
    volunteer_id: NotRequired[str]
    claimed_at: NotRequired[str]
    picked_up_at: NotRequired[str]
    delivered_at: NotRequired[str]


# --------------------------------------------------
# ALLOCATION-DELIVERY MAPPINGS
# --------------------------------------------------

class AllocationDelivery(TypedDict):
    allocation_id: str
    delivery_id: str
    created_at: str


# --------------------------------------------------
# STATUS DEFINITIONS
# --------------------------------------------------

ALLOWED_STATUSES = {
    "AssistanceReports": {
        "pending",
        "approved",
        "rejected",
        "resolved",
    },
    "ShelterRequests": {
        "open",
        "fulfilled",
    },
    "Allocations": {
        "reserved",
        "dispatched",
    },
    "Deliveries": {
        "available",
        "claimed",
        "picked_up",
        "in_transit",
        "delivered",
    },
}


def validate_status(table_name, status):
    allowed = ALLOWED_STATUSES.get(table_name)

    if allowed is None:
        raise ValueError(f"No status definition for {table_name}")

    if status not in allowed:
        raise ValueError(
            f"Invalid status '{status}' for {table_name}. "
            f"Allowed statuses: {sorted(allowed)}"
        )