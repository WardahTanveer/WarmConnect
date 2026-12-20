
import json
import unittest
from unittest.mock import patch

from backend.functions.allocations import app


class TestAllocationsHandler(unittest.TestCase):

    def make_event(self, method, path, body=None):
        return {
            "httpMethod": method,
            "path": path,
            "headers": {"Authorization": "Bearer test-token"},
            "body": json.dumps(body) if body is not None else None,
        }

    def invoke(self, event, centres=None):
        if centres is None:
            centres = [{"centre_id": "CTR-TEST-001"}]

        with patch.object(
            app,
            "protect_endpoint",
            return_value={"user_id": "USR-TEST-001"},
        ), patch.object(
            app,
            "get_collection_centres_by_owner",
            return_value=centres,
        ):
            return app.lambda_handler(event, None)

    def body(self, result):
        return json.loads(result["body"])

    def test_options_request(self):
        event = self.make_event("OPTIONS", "/collection-centre/allocations")

        result = app.lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)

    def test_authentication_rejection(self):
        event = self.make_event("GET", "/collection-centre/allocations")

        with patch.object(
            app,
            "protect_endpoint",
            side_effect=PermissionError("Access denied"),
        ):
            result = app.lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 403)
        self.assertEqual(self.body(result)["message"], "Access denied")

    def test_missing_collection_centre(self):
        event = self.make_event("GET", "/collection-centre/allocations")

        result = self.invoke(event, centres=[])

        self.assertEqual(result["statusCode"], 400)

    def test_multiple_collection_centres(self):
        event = self.make_event("GET", "/collection-centre/allocations")

        result = self.invoke(event, centres=[
            {"centre_id": "CTR-TEST-001"},
            {"centre_id": "CTR-TEST-002"},
        ])

        self.assertEqual(result["statusCode"], 409)

    def test_get_allocations(self):
        event = self.make_event("GET", "/collection-centre/allocations")

        expected = [
            {
                "allocation_id": "ALC-TEST-001",
                "status": "reserved",
                "quantity": 10,
            }
        ]

        with patch.object(
            app,
            "get_centre_allocations",
            return_value=expected,
        ) as mock_get:
            result = self.invoke(event)

        self.assertEqual(result["statusCode"], 200)
        self.assertEqual(self.body(result)["allocations"], expected)
        mock_get.assert_called_once_with("CTR-TEST-001")

    def test_create_allocation(self):
        event = self.make_event(
            "POST",
            "/collection-centre/allocations",
            {
                "request_id": "REQ-TEST-001",
                "inventory_id": "INV-TEST-001",
                "quantity": 10,
            },
        )

        expected = {
            "allocation_id": "ALC-TEST-001",
            "request_id": "REQ-TEST-001",
            "inventory_id": "INV-TEST-001",
            "quantity": 10,
            "status": "reserved",
        }

        with patch.object(
            app,
            "create_allocation",
            return_value=expected,
        ) as mock_create:
            result = self.invoke(event)

        self.assertEqual(result["statusCode"], 201)
        self.assertEqual(self.body(result)["allocation"], expected)
        mock_create.assert_called_once_with(
            request_id="REQ-TEST-001",
            inventory_id="INV-TEST-001",
            centre_id="CTR-TEST-001",
            quantity=10,
        )

    def test_create_allocation_rejects_invalid_quantity(self):
        event = self.make_event(
            "POST",
            "/collection-centre/allocations",
            {
                "request_id": "REQ-TEST-001",
                "inventory_id": "INV-TEST-001",
                "quantity": 0,
            },
        )

        with patch.object(app, "create_allocation") as mock_create:
            result = self.invoke(event)

        self.assertEqual(result["statusCode"], 400)
        mock_create.assert_not_called()

    def test_create_allocation_does_not_create_delivery(self):
        event = self.make_event(
            "POST",
            "/collection-centre/allocations",
            {
                "request_id": "REQ-TEST-001",
                "inventory_id": "INV-TEST-001",
                "quantity": 10,
            },
        )

        with patch.object(
            app,
            "create_allocation",
            return_value={"allocation_id": "ALC-TEST-001"},
        ), patch.object(app, "create_delivery") as mock_delivery:
            result = self.invoke(event)

        self.assertEqual(result["statusCode"], 201)
        mock_delivery.assert_not_called()

    def test_create_delivery(self):
        event = self.make_event(
            "POST",
            "/collection-centre/deliveries",
            {
                "allocation_ids": [
                    "ALC-TEST-001",
                    "ALC-TEST-002",
                ]
            },
        )

        expected = {"delivery_id": "DLV-TEST-001"}

        with patch.object(
            app,
            "create_delivery",
            return_value=expected,
        ) as mock_create:
            result = self.invoke(event)

        self.assertEqual(result["statusCode"], 201)
        self.assertEqual(self.body(result)["delivery"], expected)
        mock_create.assert_called_once_with(
            centre_id="CTR-TEST-001",
            allocation_ids=["ALC-TEST-001", "ALC-TEST-002"],
        )

    def test_create_delivery_rejects_empty_allocations(self):
        event = self.make_event(
            "POST",
            "/collection-centre/deliveries",
            {"allocation_ids": []},
        )

        with patch.object(app, "create_delivery") as mock_create:
            result = self.invoke(event)

        self.assertEqual(result["statusCode"], 400)
        mock_create.assert_not_called()

    def test_add_allocations_to_delivery(self):
        event = self.make_event(
            "PATCH",
            "/collection-centre/deliveries/DLV-TEST-001/allocations",
            {
                "allocation_ids": ["ALC-TEST-003"]
            },
        )

        expected = {
            "delivery_id": "DLV-TEST-001",
            "added_allocation_ids": ["ALC-TEST-003"],
        }

        with patch.object(
            app,
            "add_allocations_to_delivery",
            return_value=expected,
        ) as mock_add:
            result = self.invoke(event)

        self.assertEqual(result["statusCode"], 200)
        self.assertEqual(self.body(result)["result"], expected)
        mock_add.assert_called_once_with(
            delivery_id="DLV-TEST-001",
            centre_id="CTR-TEST-001",
            allocation_ids=["ALC-TEST-003"],
        )

    def test_add_allocations_rejects_empty_list(self):
        event = self.make_event(
            "PATCH",
            "/collection-centre/deliveries/DLV-TEST-001/allocations",
            {"allocation_ids": []},
        )

        with patch.object(
            app,
            "add_allocations_to_delivery",
        ) as mock_add:
            result = self.invoke(event)

        self.assertEqual(result["statusCode"], 400)
        mock_add.assert_not_called()

    def test_delivery_service_conflict(self):
        event = self.make_event(
            "POST",
            "/collection-centre/deliveries",
            {"allocation_ids": ["ALC-TEST-001"]},
        )

        with patch.object(
            app,
            "create_delivery",
            side_effect=ValueError("Allocation is already mapped"),
        ):
            result = self.invoke(event)

        self.assertEqual(result["statusCode"], 409)

    def test_unknown_endpoint(self):
        event = self.make_event("GET", "/collection-centre/unknown")

        result = self.invoke(event)

        self.assertEqual(result["statusCode"], 404)


if __name__ == "__main__":
    unittest.main()
