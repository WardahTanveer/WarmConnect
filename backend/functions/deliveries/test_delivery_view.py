
import json
import unittest
from unittest.mock import patch
from contextlib import ExitStack

from backend.functions.deliveries.app import lambda_handler


DELIVERY_ID = "DLV-VIEW-001"
UNSET = object()

VOLUNTEER = {
    "user_id": "USR-VIEW-VOLUNTEER",
    "role": "volunteer",
}

SHELTER_USER = {
    "user_id": "USR-VIEW-SHELTER",
    "role": "shelter",
}

CENTRE_USER = {
    "user_id": "USR-VIEW-CENTRE",
    "role": "collection_centre",
}

ADMIN = {
    "user_id": "USR-VIEW-ADMIN",
    "role": "admin",
}

DELIVERY = {
    "delivery_id": DELIVERY_ID,
    "status": "in_transit",
    "volunteer_id": VOLUNTEER["user_id"],
    "created_at": "2026-12-20T00:00:00+00:00",
}

ALLOCATION = {
    "allocation_id": "ALC-VIEW-001",
    "inventory_id": "INV-VIEW-001",
    "request_id": "REQ-VIEW-001",
    "quantity": 10,
    "status": "dispatched",
    "created_at": "2026-12-20T00:00:00+00:00",
}

INVENTORY = {
    "inventory_id": "INV-VIEW-001",
    "centre_id": "CEN-VIEW-001",
    "item_name": "Blankets",
    "category": "Clothing",
    "condition": "new",
    "address": "Collection Centre Stock Room",
    "latitude": 28.6000,
    "longitude": 77.2000,
}

REQUEST = {
    "request_id": "REQ-VIEW-001",
    "shelter_id": "SHL-VIEW-001",
    "item_name": "Blankets",
    "category": "Clothing",
    "urgency": "high",
    "address": "Shelter Address",
    "latitude": 28.6100,
    "longitude": 77.2100,
}

CENTRE = {
    "centre_id": "CEN-VIEW-001",
    "owner_id": CENTRE_USER["user_id"],
    "name": "Test Collection Centre",
    "address": "Centre Address",
    "latitude": 28.6000,
    "longitude": 77.2000,
}

SHELTER = {
    "shelter_id": "SHL-VIEW-001",
    "owner_id": SHELTER_USER["user_id"],
    "name": "Test Shelter",
    "address": "Shelter Address",
    "latitude": 28.6100,
    "longitude": 77.2100,
}

LOCATION = {
    "delivery_id": DELIVERY_ID,
    "latitude": "28.6050",
    "longitude": "77.2050",
    "accuracy": "10",
    "updated_at": "2026-12-20T00:10:00+00:00",
    "expires_in": 120,
}


def make_event(method="GET", path=None):
    return {
        "httpMethod": method,
        "path": path or f"/deliveries/{DELIVERY_ID}",
        "headers": {
            "Authorization": "Bearer test-token",
        },
        "body": None,
    }


def read_body(result):
    return json.loads(result["body"])


class TestSharedDeliveryView(unittest.TestCase):

    def run_view(
        self,
        user,
        delivery=UNSET,
        allocations=UNSET,
        inventory=UNSET,
        request=UNSET,
        centre=UNSET,
        shelter=UNSET,
        owned_centres=UNSET,
        owned_shelters=UNSET,
        location=UNSET,
    ):
        delivery = (
            DELIVERY.copy()
            if delivery is UNSET
            else delivery
        )

        allocations = (
            [ALLOCATION.copy()]
            if allocations is UNSET
            else allocations
        )

        inventory = (
            INVENTORY.copy()
            if inventory is UNSET
            else inventory
        )

        request = (
            REQUEST.copy()
            if request is UNSET
            else request
        )

        centre = (
            CENTRE.copy()
            if centre is UNSET
            else centre
        )

        shelter = (
            SHELTER.copy()
            if shelter is UNSET
            else shelter
        )

        owned_centres = (
            [centre]
            if owned_centres is UNSET
            else owned_centres
        )

        owned_shelters = (
            [shelter]
            if owned_shelters is UNSET
            else owned_shelters
        )

        location = (
            LOCATION.copy()
            if location is UNSET
            else location
        )

        event = make_event()

        with ExitStack() as stack:
            stack.enter_context(patch(
                "backend.functions.deliveries.app.protect_endpoint",
                return_value=user,
            ))

            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_delivery",
                return_value=delivery,
            ))

            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_delivery_allocations",
                return_value=allocations,
            ))

            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_inventory_item",
                return_value=inventory,
            ))

            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_shelter_request",
                return_value=request,
            ))

            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_collection_centre",
                return_value=centre,
            ))

            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_shelter",
                return_value=shelter,
            ))

            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_collection_centres_by_owner",
                return_value=owned_centres,
            ))

            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_shelter_by_owner",
                return_value=owned_shelters,
            ))

            location_mock = stack.enter_context(patch(
                "backend.functions.deliveries.app.get_delivery_location",
                return_value=location,
            ))

            result = lambda_handler(event, None)

        return result, location_mock

    # SUCCESSFUL ACCESS

    def test_assigned_volunteer_can_view_delivery(self):
        result, location_mock = self.run_view(VOLUNTEER)

        body = read_body(result)

        self.assertEqual(result["statusCode"], 200)
        self.assertTrue(body["success"])

        delivery = body["delivery"]

        self.assertEqual(delivery["delivery_id"], DELIVERY_ID)

        self.assertEqual(
            delivery["source_collection_centre"]["centre_id"],
            CENTRE["centre_id"],
        )

        self.assertEqual(
            delivery["destination_shelter"]["shelter_id"],
            SHELTER["shelter_id"],
        )

        self.assertEqual(len(delivery["allocations"]), 1)
        self.assertEqual(delivery["live_location"], LOCATION)

        location_mock.assert_called_once_with(DELIVERY_ID)

    def test_destination_shelter_owner_can_view_delivery(self):
        result, location_mock = self.run_view(SHELTER_USER)

        self.assertEqual(result["statusCode"], 200)
        self.assertTrue(read_body(result)["success"])
        location_mock.assert_called_once_with(DELIVERY_ID)

    def test_source_collection_centre_owner_can_view_delivery(self):
        result, location_mock = self.run_view(CENTRE_USER)

        self.assertEqual(result["statusCode"], 200)
        self.assertTrue(read_body(result)["success"])
        location_mock.assert_called_once_with(DELIVERY_ID)

    def test_admin_can_view_delivery(self):
        result, location_mock = self.run_view(ADMIN)

        self.assertEqual(result["statusCode"], 200)
        self.assertTrue(read_body(result)["success"])
        location_mock.assert_called_once_with(DELIVERY_ID)

    # ACCESS DENIAL

    def test_unassigned_volunteer_cannot_view_delivery(self):
        other_volunteer = {
            **VOLUNTEER,
            "user_id": "USR-OTHER-VOLUNTEER",
        }

        result, location_mock = self.run_view(other_volunteer)

        self.assertEqual(result["statusCode"], 403)
        self.assertFalse(read_body(result)["success"])
        location_mock.assert_not_called()

    def test_unrelated_shelter_cannot_view_delivery(self):
        unrelated_shelter = {
            "shelter_id": "SHL-OTHER",
            "owner_id": SHELTER_USER["user_id"],
        }

        result, location_mock = self.run_view(
            SHELTER_USER,
            owned_shelters=[unrelated_shelter],
        )

        self.assertEqual(result["statusCode"], 403)
        location_mock.assert_not_called()

    def test_unrelated_centre_cannot_view_delivery(self):
        unrelated_centre = {
            "centre_id": "CEN-OTHER",
            "owner_id": CENTRE_USER["user_id"],
        }

        result, location_mock = self.run_view(
            CENTRE_USER,
            owned_centres=[unrelated_centre],
        )

        self.assertEqual(result["statusCode"], 403)
        location_mock.assert_not_called()

    # DELIVERY VALIDATION

    def test_missing_delivery_returns_404(self):
        result, location_mock = self.run_view(
            VOLUNTEER,
            delivery=None,
        )

        self.assertEqual(result["statusCode"], 404)
        location_mock.assert_not_called()

    def test_empty_allocations_return_409(self):
        result, location_mock = self.run_view(
            VOLUNTEER,
            allocations=[],
        )

        self.assertEqual(result["statusCode"], 409)
        self.assertFalse(read_body(result)["success"])
        location_mock.assert_not_called()

    def test_missing_inventory_returns_409(self):
        result, location_mock = self.run_view(
            VOLUNTEER,
            inventory=None,
        )

        self.assertEqual(result["statusCode"], 409)
        location_mock.assert_not_called()

    def test_missing_request_returns_409(self):
        result, location_mock = self.run_view(
            VOLUNTEER,
            request=None,
        )

        self.assertEqual(result["statusCode"], 409)
        location_mock.assert_not_called()

    def test_missing_collection_centre_returns_409(self):
        result, location_mock = self.run_view(
            VOLUNTEER,
            centre=None,
        )

        self.assertEqual(result["statusCode"], 409)
        location_mock.assert_not_called()

    def test_missing_shelter_returns_409(self):
        result, location_mock = self.run_view(
            VOLUNTEER,
            shelter=None,
        )

        self.assertEqual(result["statusCode"], 409)
        location_mock.assert_not_called()

    def test_different_collection_centres_return_409(self):
        second_allocation = {
            **ALLOCATION,
            "allocation_id": "ALC-VIEW-002",
            "inventory_id": "INV-VIEW-002",
        }

        def get_inventory(inventory_id):
            if inventory_id == "INV-VIEW-002":
                return {
                    **INVENTORY,
                    "inventory_id": inventory_id,
                    "centre_id": "CEN-OTHER",
                }

            return INVENTORY.copy()

        with ExitStack() as stack:
            stack.enter_context(patch(
                "backend.functions.deliveries.app.protect_endpoint",
                return_value=VOLUNTEER,
            ))
            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_delivery",
                return_value=DELIVERY.copy(),
            ))
            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_delivery_allocations",
                return_value=[ALLOCATION.copy(), second_allocation],
            ))
            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_inventory_item",
                side_effect=get_inventory,
            ))
            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_shelter_request",
                return_value=REQUEST.copy(),
            ))
            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_collection_centre",
                side_effect=[
                    CENTRE.copy(),
                    {
                        **CENTRE,
                        "centre_id": "CEN-OTHER",
                    },
                ],
            ))
            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_shelter",
                return_value=SHELTER.copy(),
            ))
            location_mock = stack.enter_context(patch(
                "backend.functions.deliveries.app.get_delivery_location"
            ))

            result = lambda_handler(make_event(), None)

        self.assertEqual(result["statusCode"], 409)
        location_mock.assert_not_called()

    def test_different_shelters_return_409(self):
        second_allocation = {
            **ALLOCATION,
            "allocation_id": "ALC-VIEW-002",
            "request_id": "REQ-VIEW-002",
        }

        def get_request(request_id):
            if request_id == "REQ-VIEW-002":
                return {
                    **REQUEST,
                    "request_id": request_id,
                    "shelter_id": "SHL-OTHER",
                }

            return REQUEST.copy()

        with ExitStack() as stack:
            stack.enter_context(patch(
                "backend.functions.deliveries.app.protect_endpoint",
                return_value=VOLUNTEER,
            ))
            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_delivery",
                return_value=DELIVERY.copy(),
            ))
            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_delivery_allocations",
                return_value=[ALLOCATION.copy(), second_allocation],
            ))
            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_inventory_item",
                return_value=INVENTORY.copy(),
            ))
            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_shelter_request",
                side_effect=get_request,
            ))
            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_collection_centre",
                return_value=CENTRE.copy(),
            ))
            stack.enter_context(patch(
                "backend.functions.deliveries.app.get_shelter",
                side_effect=[
                    SHELTER.copy(),
                    {
                        **SHELTER,
                        "shelter_id": "SHL-OTHER",
                    },
                ],
            ))
            location_mock = stack.enter_context(patch(
                "backend.functions.deliveries.app.get_delivery_location"
            ))

            result = lambda_handler(make_event(), None)

        self.assertEqual(result["statusCode"], 409)
        location_mock.assert_not_called()

    # LIVE LOCATION

    def test_live_location_is_not_requested_when_not_in_transit(self):
        delivery = {
            **DELIVERY,
            "status": "picked_up",
        }

        result, location_mock = self.run_view(
            VOLUNTEER,
            delivery=delivery,
        )

        self.assertEqual(result["statusCode"], 200)
        self.assertIsNone(
            read_body(result)["delivery"]["live_location"]
        )

        location_mock.assert_not_called()

    def test_missing_live_location_does_not_block_delivery_view(self):
        result, location_mock = self.run_view(
            VOLUNTEER,
            location=None,
        )

        self.assertEqual(result["statusCode"], 200)
        self.assertTrue(read_body(result)["success"])
        self.assertIsNone(
            read_body(result)["delivery"]["live_location"]
        )
        location_mock.assert_called_once_with(DELIVERY_ID)

    # ROUTING AND AUTHORIZATION

    def test_shared_endpoint_accepts_all_four_roles(self):
        for user in [
            VOLUNTEER,
            SHELTER_USER,
            CENTRE_USER,
            ADMIN,
        ]:
            with self.subTest(role=user["role"]):
                with patch(
                    "backend.functions.deliveries.app.protect_endpoint",
                    return_value=user,
                ) as auth, patch(
                    "backend.functions.deliveries.app.get_delivery",
                    return_value=DELIVERY.copy(),
                ), patch(
                    "backend.functions.deliveries.app.get_delivery_allocations",
                    return_value=[ALLOCATION.copy()],
                ), patch(
                    "backend.functions.deliveries.app.get_inventory_item",
                    return_value=INVENTORY.copy(),
                ), patch(
                    "backend.functions.deliveries.app.get_shelter_request",
                    return_value=REQUEST.copy(),
                ), patch(
                    "backend.functions.deliveries.app.get_collection_centre",
                    return_value=CENTRE.copy(),
                ), patch(
                    "backend.functions.deliveries.app.get_shelter",
                    return_value=SHELTER.copy(),
                ), patch(
                    "backend.functions.deliveries.app.get_shelter_by_owner",
                    return_value=[SHELTER.copy()],
                ), patch(
                    "backend.functions.deliveries.app.get_collection_centres_by_owner",
                    return_value=[CENTRE.copy()],
                ), patch(
                    "backend.functions.deliveries.app.get_delivery_location",
                    return_value=LOCATION.copy(),
                ):
                    result = lambda_handler(make_event(), None)

                self.assertEqual(result["statusCode"], 200)

                self.assertEqual(
                    auth.call_args.kwargs["allowed_roles"],
                    [
                        "volunteer",
                        "shelter",
                        "collection_centre",
                        "admin",
                    ],
                )

    def test_unknown_delivery_route_returns_404(self):
        event = make_event(
            path="/deliveries/unknown/action",
        )

        with patch(
            "backend.functions.deliveries.app.protect_endpoint",
            return_value=VOLUNTEER,
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 404)


if __name__ == "__main__":
    unittest.main()
