
import json
import unittest
from unittest.mock import patch

from backend.functions.volunteer.app import lambda_handler


VOLUNTEER = {
    "user_id": "USR-RICH-VOLUNTEER-001",
    "role": "volunteer",
}

DELIVERY_ID = "DLV-OTP-001"
SHELTER_ID = "SHL-001"
OTP = "123456"
RESERVATION_ID = "reservation-test-001"

DELIVERY = {
    "delivery_id": DELIVERY_ID,
    "status": "in_transit",
    "volunteer_id": VOLUNTEER["user_id"],
}

RECEIPT_RESULT = {
    "delivery_id": DELIVERY_ID,
    "status": "delivered",
    "confirmed_requests": 1,
}


def make_event(method, path, body=None):
    return {
        "httpMethod": method,
        "path": path,
        "headers": {
            "Authorization": "Bearer test-token",
        },
        "body": json.dumps(body) if body is not None else None,
    }


def read_body(result):
    return json.loads(result["body"])


class TestVolunteerHandler(unittest.TestCase):

    def setUp(self):
        self.auth = patch(
            "backend.functions.volunteer.app.protect_endpoint",
            return_value=VOLUNTEER,
        )
        self.auth.start()
        self.addCleanup(self.auth.stop)

    def make_receipt_event(self, body=None):
        return make_event(
            "POST",
            f"/volunteer/deliveries/{DELIVERY_ID}/confirm-receipt",
            body,
        )

    def mock_receipt_preconditions(self):
        return patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.get_delivery_shelter_id",
            return_value=SHELTER_ID,
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp",
            return_value=True,
        )

    # AUTHENTICATION AND GENERAL ROUTES

    def test_options(self):
        event = make_event(
            "OPTIONS",
            "/volunteer/deliveries/available",
        )

        with patch(
            "backend.functions.volunteer.app.protect_endpoint"
        ) as auth:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)
        self.assertTrue(read_body(result)["success"])
        auth.assert_not_called()

    def test_authentication_rejected(self):
        event = make_event(
            "GET",
            "/volunteer/deliveries/available",
        )

        with patch(
            "backend.functions.volunteer.app.protect_endpoint",
            side_effect=PermissionError("Invalid token"),
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 403)
        self.assertFalse(read_body(result)["success"])

    def test_authentication_error(self):
        event = make_event(
            "GET",
            "/volunteer/deliveries/available",
        )

        with patch(
            "backend.functions.volunteer.app.protect_endpoint",
            side_effect=RuntimeError("Authentication service failed"),
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 500)

    # DELIVERY LISTING

    def test_available_deliveries(self):
        event = make_event(
            "GET",
            "/volunteer/deliveries/available",
        )

        deliveries = [
            {
                "delivery_id": "DLV-001",
                "status": "available",
            }
        ]

        with patch(
            "backend.functions.volunteer.app.list_available_deliveries",
            return_value=deliveries,
        ), patch(
            "backend.functions.volunteer.app.enrich_deliveries",
            return_value=deliveries,
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)
        self.assertEqual(
            read_body(result)["deliveries"],
            deliveries,
        )

    def test_my_deliveries(self):
        event = make_event(
            "GET",
            "/volunteer/deliveries/mine",
        )

        deliveries = [
            {
                "delivery_id": "DLV-002",
                "status": "claimed",
                "volunteer_id": VOLUNTEER["user_id"],
            }
        ]

        with patch(
            "backend.functions.volunteer.app.list_deliveries_by_volunteer",
            return_value=deliveries,
        ) as list_mock, patch(
            "backend.functions.volunteer.app.enrich_deliveries",
            return_value=deliveries,
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)
        list_mock.assert_called_once_with(VOLUNTEER["user_id"])

    def test_available_delivery_fetch_error(self):
        event = make_event(
            "GET",
            "/volunteer/deliveries/available",
        )

        with patch(
            "backend.functions.volunteer.app.list_available_deliveries",
            side_effect=Exception("Database unavailable"),
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 500)

    # CLAIM AND RELEASE

    def test_claim_delivery(self):
        event = make_event(
            "POST",
            "/volunteer/deliveries/DLV-001/claim",
        )

        delivery = {
            "delivery_id": "DLV-001",
            "status": "claimed",
            "volunteer_id": VOLUNTEER["user_id"],
        }

        with patch(
            "backend.functions.volunteer.app.claim_delivery",
            return_value=delivery,
        ) as claim_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)
        claim_mock.assert_called_once_with(
            delivery_id="DLV-001",
            volunteer_id=VOLUNTEER["user_id"],
        )

    def test_claim_conflict(self):
        event = make_event(
            "POST",
            "/volunteer/deliveries/DLV-001/claim",
        )

        with patch(
            "backend.functions.volunteer.app.claim_delivery",
            side_effect=ValueError("This delivery is no longer available."),
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 409)

    def test_release_delivery(self):
        event = make_event(
            "POST",
            "/volunteer/deliveries/DLV-001/release",
        )

        delivery = {
            "delivery_id": "DLV-001",
            "status": "available",
        }

        with patch(
            "backend.functions.volunteer.app.release_delivery",
            return_value=delivery,
        ) as release_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)
        release_mock.assert_called_once_with(
            delivery_id="DLV-001",
            volunteer_id=VOLUNTEER["user_id"],
        )

    def test_release_conflict(self):
        event = make_event(
            "POST",
            "/volunteer/deliveries/DLV-001/release",
        )

        with patch(
            "backend.functions.volunteer.app.release_delivery",
            side_effect=ValueError("Delivery ownership or status has changed."),
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 409)

    # DELIVERY STATUS

    def test_pickup_delivery(self):
        event = make_event(
            "POST",
            "/volunteer/deliveries/DLV-001/status",
            {"status": "picked_up"},
        )

        pickup_result = {
            "delivery_id": "DLV-001",
            "status": "picked_up",
            "picked_up_at": "2026-12-20T00:00:00+00:00",
        }

        with patch(
            "backend.functions.volunteer.app.pickup_delivery",
            return_value=pickup_result,
        ) as pickup_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)
        pickup_mock.assert_called_once_with(
            delivery_id="DLV-001",
            volunteer_id=VOLUNTEER["user_id"],
        )

    def test_in_transit_delivery(self):
        event = make_event(
            "POST",
            "/volunteer/deliveries/DLV-001/status",
            {"status": "in_transit"},
        )

        delivery = {
            "delivery_id": "DLV-001",
            "status": "in_transit",
        }

        with patch(
            "backend.functions.volunteer.app.mark_delivery_in_transit",
            return_value=delivery,
        ) as transit_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)
        transit_mock.assert_called_once_with(
            delivery_id="DLV-001",
            volunteer_id=VOLUNTEER["user_id"],
        )

    def test_invalid_status(self):
        event = make_event(
            "POST",
            "/volunteer/deliveries/DLV-001/status",
            {"status": "delivered"},
        )

        with patch(
            "backend.functions.volunteer.app.pickup_delivery"
        ) as pickup_mock, patch(
            "backend.functions.volunteer.app.mark_delivery_in_transit"
        ) as transit_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)
        pickup_mock.assert_not_called()
        transit_mock.assert_not_called()

    def test_invalid_json(self):
        event = make_event(
            "POST",
            "/volunteer/deliveries/DLV-001/status",
        )
        event["body"] = "{invalid json"

        result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)
        self.assertIn(
            "Invalid JSON",
            read_body(result)["message"],
        )

    # RECEIPT CONFIRMATION: VALIDATION

    def test_receipt_missing_delivery(self):
        event = self.make_receipt_event({"otp": OTP})

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=None,
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 404)

    def test_receipt_wrong_volunteer(self):
        event = self.make_receipt_event({"otp": OTP})

        delivery = {
            **DELIVERY,
            "volunteer_id": "OTHER-VOLUNTEER",
        }

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=delivery,
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp"
        ) as reserve_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 403)
        reserve_mock.assert_not_called()

    def test_receipt_wrong_delivery_status(self):
        event = self.make_receipt_event({"otp": OTP})

        delivery = {
            **DELIVERY,
            "status": "picked_up",
        }

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=delivery,
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp"
        ) as reserve_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 409)
        reserve_mock.assert_not_called()

    def test_receipt_missing_otp(self):
        event = self.make_receipt_event({})

        with patch(
            "backend.functions.volunteer.app.get_delivery"
        ) as delivery_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)
        delivery_mock.assert_not_called()

    def test_receipt_invalid_otp(self):
        event = self.make_receipt_event({"otp": "12AB56"})

        with patch(
            "backend.functions.volunteer.app.get_delivery"
        ) as delivery_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)
        delivery_mock.assert_not_called()

    def test_receipt_short_otp(self):
        event = self.make_receipt_event({"otp": "12345"})

        result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)

    def test_receipt_non_string_otp(self):
        event = self.make_receipt_event({"otp": 123456})

        result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)

    def test_receipt_invalid_json(self):
        event = self.make_receipt_event()
        event["body"] = "{invalid json"

        result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)

    def test_receipt_destination_validation_failure(self):
        event = self.make_receipt_event({"otp": OTP})

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.get_delivery_shelter_id",
            side_effect=ValueError("Delivery allocations belong to different shelters."),
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp"
        ) as reserve_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 409)
        reserve_mock.assert_not_called()

    def test_receipt_destination_validation_error(self):
        event = self.make_receipt_event({"otp": OTP})

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.get_delivery_shelter_id",
            side_effect=RuntimeError("Database unavailable"),
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp"
        ) as reserve_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 500)
        reserve_mock.assert_not_called()

    # RECEIPT CONFIRMATION: OTP RESERVATION

    def test_receipt_otp_rejected(self):
        event = self.make_receipt_event({"otp": OTP})

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.get_delivery_shelter_id",
            return_value=SHELTER_ID,
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp",
            return_value=False,
        ), patch(
            "backend.functions.volunteer.app.confirm_delivery_receipt"
        ) as confirm_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)
        confirm_mock.assert_not_called()

    def test_receipt_otp_reservation_error(self):
        event = self.make_receipt_event({"otp": OTP})

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.get_delivery_shelter_id",
            return_value=SHELTER_ID,
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp",
            side_effect=RuntimeError("Redis unavailable"),
        ), patch(
            "backend.functions.volunteer.app.confirm_delivery_receipt"
        ) as confirm_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 500)
        confirm_mock.assert_not_called()

    # RECEIPT CONFIRMATION: SUCCESS

    def test_receipt_confirmation_success(self):
        event = self.make_receipt_event({"otp": OTP})

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.get_delivery_shelter_id",
            return_value=SHELTER_ID,
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp",
            return_value=True,
        ) as reserve_mock, patch(
            "backend.functions.volunteer.app.confirm_delivery_receipt",
            return_value=RECEIPT_RESULT,
        ) as confirm_mock, patch(
            "backend.functions.volunteer.app.consume_confirmation_otp",
            return_value=True,
        ) as consume_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)
        self.assertTrue(read_body(result)["success"])
        self.assertEqual(
            read_body(result)["delivery"],
            RECEIPT_RESULT,
        )

        reservation_id = reserve_mock.call_args.args[2]

        reserve_mock.assert_called_once_with(
            DELIVERY_ID,
            OTP,
            reservation_id,
        )

        confirm_mock.assert_called_once_with(
            delivery_id=DELIVERY_ID,
            shelter_id=SHELTER_ID,
        )

        consume_mock.assert_called_once_with(
            DELIVERY_ID,
            reservation_id,
        )

    def test_receipt_otp_consumption_failure_does_not_reverse_success(self):
        event = self.make_receipt_event({"otp": OTP})

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.get_delivery_shelter_id",
            return_value=SHELTER_ID,
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp",
            return_value=True,
        ), patch(
            "backend.functions.volunteer.app.confirm_delivery_receipt",
            return_value=RECEIPT_RESULT,
        ), patch(
            "backend.functions.volunteer.app.consume_confirmation_otp",
            return_value=False,
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)
        self.assertTrue(read_body(result)["success"])

    def test_receipt_otp_consumption_exception_does_not_reverse_success(self):
        event = self.make_receipt_event({"otp": OTP})

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.get_delivery_shelter_id",
            return_value=SHELTER_ID,
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp",
            return_value=True,
        ), patch(
            "backend.functions.volunteer.app.confirm_delivery_receipt",
            return_value=RECEIPT_RESULT,
        ), patch(
            "backend.functions.volunteer.app.consume_confirmation_otp",
            side_effect=RuntimeError("Redis unavailable"),
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 200)

    # RECEIPT CONFIRMATION: TRANSACTION FAILURES

    def test_receipt_transaction_conflict_releases_otp(self):
        event = self.make_receipt_event({"otp": OTP})

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.get_delivery_shelter_id",
            return_value=SHELTER_ID,
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp",
            return_value=True,
        ) as reserve_mock, patch(
            "backend.functions.volunteer.app.confirm_delivery_receipt",
            side_effect=ValueError("Delivery state has changed."),
        ), patch(
            "backend.functions.volunteer.app.release_confirmation_otp",
            return_value=True,
        ) as release_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 409)

        reservation_id = reserve_mock.call_args.args[2]

        release_mock.assert_called_once_with(
            DELIVERY_ID,
            reservation_id,
        )

    def test_receipt_transaction_error_releases_otp(self):
        event = self.make_receipt_event({"otp": OTP})

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.get_delivery_shelter_id",
            return_value=SHELTER_ID,
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp",
            return_value=True,
        ) as reserve_mock, patch(
            "backend.functions.volunteer.app.confirm_delivery_receipt",
            side_effect=RuntimeError("Database unavailable"),
        ), patch(
            "backend.functions.volunteer.app.release_confirmation_otp",
            return_value=True,
        ) as release_mock:
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 500)

        reservation_id = reserve_mock.call_args.args[2]

        release_mock.assert_called_once_with(
            DELIVERY_ID,
            reservation_id,
        )

    def test_receipt_otp_release_error_does_not_hide_transaction_conflict(self):
        event = self.make_receipt_event({"otp": OTP})

        with patch(
            "backend.functions.volunteer.app.get_delivery",
            return_value=DELIVERY.copy(),
        ), patch(
            "backend.functions.volunteer.app.get_delivery_shelter_id",
            return_value=SHELTER_ID,
        ), patch(
            "backend.functions.volunteer.app.reserve_confirmation_otp",
            return_value=True,
        ), patch(
            "backend.functions.volunteer.app.confirm_delivery_receipt",
            side_effect=ValueError("Delivery state has changed."),
        ), patch(
            "backend.functions.volunteer.app.release_confirmation_otp",
            side_effect=RuntimeError("Redis unavailable"),
        ):
            result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 409)

    # ROUTING

    def test_missing_delivery_id(self):
        event = make_event(
            "POST",
            "/volunteer/deliveries//claim",
        )

        result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)

    def test_missing_receipt_delivery_id(self):
        event = make_event(
            "POST",
            "/volunteer/deliveries//confirm-receipt",
            {"otp": OTP},
        )

        result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 400)

    def test_unknown_endpoint(self):
        event = make_event(
            "GET",
            "/volunteer/unknown",
        )

        result = lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 404)


if __name__ == "__main__":
    unittest.main()
