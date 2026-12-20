
import json
import unittest
from unittest.mock import patch

from backend.functions.volunteer.app import lambda_handler


VOLUNTEER = {
    "user_id": "USR-TEST-VOLUNTEER",
    "role": "volunteer",
}

DELIVERY_ID = "DLV-LOCATION-001"

DELIVERY = {
    "delivery_id": DELIVERY_ID,
    "status": "in_transit",
    "volunteer_id": VOLUNTEER["user_id"],
}

LOCATION = {
    "delivery_id": DELIVERY_ID,
    "latitude": "28.6139",
    "longitude": "77.209",
    "accuracy": "12.5",
    "updated_at": "2026-12-20T10:00:00+00:00",
    "expires_in": 120,
}


def make_event(body=None):
    return {
        "httpMethod": "POST",
        "path": f"/volunteer/deliveries/{DELIVERY_ID}/location",
        "headers": {
            "Authorization": "Bearer test-token",
        },
        "body": json.dumps(body) if body is not None else None,
    }


def read_body(result):
    return json.loads(result["body"])


class TestVolunteerLocationEndpoint(unittest.TestCase):

    def setUp(self):
        self.auth = patch(
            "backend.functions.volunteer.app.protect_endpoint",
            return_value=VOLUNTEER,
        )
        self.auth.start()
        self.addCleanup(self.auth.stop)

    def test_location_update_success(self):
        event = make_event({
            "latitude": 28.6139,
            "longitude": 77.2090,
            "accuracy": 12.5,
        })

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.update_delivery_location",
            return_value=LOCATION.copy(),
        ) as location_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)
        self.assertTrue(read_body(result)["success"])
        self.assertEqual(
            read_body(result)["location"],
            LOCATION,
        )

        location_mock.assert_called_once_with(
            delivery_id=DELIVERY_ID,
            latitude=28.6139,
            longitude=77.2090,
            accuracy=12.5,
        )

    def test_location_update_without_accuracy(self):
        event = make_event({
            "latitude": 28.6139,
            "longitude": 77.2090,
        })

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.update_delivery_location",
            return_value=LOCATION.copy(),
        ) as location_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)

        location_mock.assert_called_once_with(
            delivery_id=DELIVERY_ID,
            latitude=28.6139,
            longitude=77.2090,
            accuracy=None,
        )

    def test_delivery_not_found(self):
        event = make_event({
            "latitude": 28.6139,
            "longitude": 77.2090,
        })

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=None,
        ), patch(
            "backend.functions.volunteer.app.update_delivery_location"
        ) as location_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 404)
        location_mock.assert_not_called()

    def test_wrong_volunteer(self):
        event = make_event({
            "latitude": 28.6139,
            "longitude": 77.2090,
        })

        delivery = {
            **DELIVERY,
            "volunteer_id": "OTHER-VOLUNTEER",
        }

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=delivery,
        ), patch(
            "backend.functions.volunteer.app.update_delivery_location"
        ) as location_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 403)
        location_mock.assert_not_called()

    def test_delivery_not_in_transit(self):
        event = make_event({
            "latitude": 28.6139,
            "longitude": 77.2090,
        })

        delivery = {
            **DELIVERY,
            "status": "picked_up",
        }

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=delivery,
        ), patch(
            "backend.functions.volunteer.app.update_delivery_location"
        ) as location_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 409)
        location_mock.assert_not_called()

    def test_missing_coordinates(self):
        event = make_event({
            "latitude": 28.6139,
        })

        with patch(
            "backend.functions.volunteer.app.get_delivery"
        ) as delivery_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)
        delivery_mock.assert_not_called()

    def test_empty_body(self):
        event = make_event({})

        result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)

    def test_invalid_json(self):
        event = make_event()
        event["body"] = "{invalid json"

        result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)
        self.assertIn(
            "Invalid JSON",
            read_body(result)["message"],
        )

    def test_non_object_body(self):
        event = make_event()
        event["body"] = json.dumps([28.6139, 77.2090])

        result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)

    def test_unexpected_fields(self):
        event = make_event({
            "latitude": 28.6139,
            "longitude": 77.2090,
            "delivery_id": "ANOTHER-DELIVERY",
        })

        result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)

    def test_invalid_coordinates(self):
        invalid_values = [
            91,
            -91,
            "28.6139",
            True,
            float("nan"),
        ]

        for latitude in invalid_values:
            with self.subTest(latitude=latitude):
                event = make_event({
                    "latitude": latitude,
                    "longitude": 77.2090,
                })

                with patch(
                    "backend.functions.volunteer.app.get_delivery",
                    return_value=DELIVERY.copy(),
                ), patch(
                    "backend.functions.volunteer.app.update_delivery_location",
                    side_effect=ValueError("Invalid latitude."),
                ):
                    result = lambda_handler(event, None)

                self.assertEqual(result["statusCode"], 400)

    def test_invalid_accuracy(self):
        event = make_event({
            "latitude": 28.6139,
            "longitude": 77.2090,
            "accuracy": -1,
        })

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.update_delivery_location",
            side_effect=ValueError("Invalid location accuracy."),
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)

    def test_location_storage_error(self):
        event = make_event({
            "latitude": 28.6139,
            "longitude": 77.2090,
        })

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.update_delivery_location",
            side_effect=RuntimeError("Redis unavailable"),
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 500)

    def test_delivery_lookup_error(self):
        event = make_event({
            "latitude": 28.6139,
            "longitude": 77.2090,
        })

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            side_effect=RuntimeError("Database unavailable"),
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 500)


if __name__ == "__main__":
    unittest.main()
