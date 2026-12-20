
import os
import unittest
import uuid

from backend.realtime.redis_client import redis_client
from backend.realtime.otp_service import (
    generate_confirmation_otp,
    verify_confirmation_otp,
    reserve_confirmation_otp,
    consume_confirmation_otp,
    release_confirmation_otp,
    get_otp_key
)


class TestOTPService(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        os.environ["WARMCONNECT_OTP_SECRET"] = (
            "warmconnect-test-secret-32-characters-minimum"
        )

    def setUp(self):
        self.delivery_id = f"TEST-{uuid.uuid4()}"
        self.reservation_id = str(uuid.uuid4())

    def tearDown(self):
        redis_client.delete(get_otp_key(self.delivery_id))

    def test_generate_otp(self):
        result = generate_confirmation_otp(self.delivery_id)

        self.assertEqual(len(result["otp"]), 6)
        self.assertTrue(result["otp"].isdigit())
        self.assertEqual(result["expires_in"], 300)

        stored = redis_client.hgetall(
            get_otp_key(self.delivery_id)
        )

        self.assertIn("otp_hash", stored)
        self.assertNotEqual(stored["otp_hash"], result["otp"])
        self.assertEqual(stored["state"], "pending")

    def test_successful_verification(self):
        result = generate_confirmation_otp(self.delivery_id)

        self.assertTrue(
            verify_confirmation_otp(
                self.delivery_id,
                result["otp"]
            )
        )

        self.assertFalse(
            verify_confirmation_otp(
                self.delivery_id,
                result["otp"]
            )
        )

    def test_wrong_otp(self):
        generate_confirmation_otp(self.delivery_id)

        self.assertFalse(
            verify_confirmation_otp(
                self.delivery_id,
                "000000"
            )
        )

    def test_maximum_attempts(self):
        result = generate_confirmation_otp(self.delivery_id)
        wrong_otp = (
            "000000" if result["otp"] != "000000"
            else "000001"
        )

        for _ in range(5):
            self.assertFalse(
                verify_confirmation_otp(
                    self.delivery_id,
                    wrong_otp
                )
            )

        self.assertFalse(
            verify_confirmation_otp(
                self.delivery_id,
                result["otp"]
            )
        )

    def test_expired_otp(self):
        generate_confirmation_otp(self.delivery_id)

        redis_client.expire(
            get_otp_key(self.delivery_id),
            0
        )

        self.assertFalse(
            verify_confirmation_otp(
                self.delivery_id,
                "123456"
            )
        )

    def test_invalid_otp_format(self):
        generate_confirmation_otp(self.delivery_id)

        self.assertFalse(
            verify_confirmation_otp(
                self.delivery_id,
                "12345"
            )
        )

        self.assertFalse(
            verify_confirmation_otp(
                self.delivery_id,
                "abcdef"
            )
        )

    def test_reserve_valid_otp(self):
        result = generate_confirmation_otp(self.delivery_id)

        self.assertTrue(
            reserve_confirmation_otp(
                self.delivery_id,
                result["otp"],
                self.reservation_id
            )
        )

        stored = redis_client.hgetall(
            get_otp_key(self.delivery_id)
        )

        self.assertEqual(stored["state"], "reserved")
        self.assertEqual(
            stored["reservation_id"],
            self.reservation_id
        )

    def test_second_reservation_rejected(self):
        result = generate_confirmation_otp(self.delivery_id)

        self.assertTrue(
            reserve_confirmation_otp(
                self.delivery_id,
                result["otp"],
                self.reservation_id
            )
        )

        self.assertFalse(
            reserve_confirmation_otp(
                self.delivery_id,
                result["otp"],
                str(uuid.uuid4())
            )
        )

    def test_release_allows_retry(self):
        result = generate_confirmation_otp(self.delivery_id)

        self.assertTrue(
            reserve_confirmation_otp(
                self.delivery_id,
                result["otp"],
                self.reservation_id
            )
        )

        self.assertTrue(
            release_confirmation_otp(
                self.delivery_id,
                self.reservation_id
            )
        )

        stored = redis_client.hgetall(
            get_otp_key(self.delivery_id)
        )

        self.assertEqual(stored["state"], "pending")
        self.assertNotIn("reservation_id", stored)

        retry_id = str(uuid.uuid4())

        self.assertTrue(
            reserve_confirmation_otp(
                self.delivery_id,
                result["otp"],
                retry_id
            )
        )

    def test_consume_after_reservation(self):
        result = generate_confirmation_otp(self.delivery_id)

        self.assertTrue(
            reserve_confirmation_otp(
                self.delivery_id,
                result["otp"],
                self.reservation_id
            )
        )

        self.assertTrue(
            consume_confirmation_otp(
                self.delivery_id,
                self.reservation_id
            )
        )

        self.assertFalse(
            redis_client.exists(
                get_otp_key(self.delivery_id)
            )
        )

    def test_wrong_reservation_cannot_consume(self):
        result = generate_confirmation_otp(self.delivery_id)

        self.assertTrue(
            reserve_confirmation_otp(
                self.delivery_id,
                result["otp"],
                self.reservation_id
            )
        )

        self.assertFalse(
            consume_confirmation_otp(
                self.delivery_id,
                str(uuid.uuid4())
            )
        )

        self.assertTrue(
            redis_client.exists(
                get_otp_key(self.delivery_id)
            )
        )

    def test_wrong_reservation_cannot_release(self):
        result = generate_confirmation_otp(self.delivery_id)

        self.assertTrue(
            reserve_confirmation_otp(
                self.delivery_id,
                result["otp"],
                self.reservation_id
            )
        )

        self.assertFalse(
            release_confirmation_otp(
                self.delivery_id,
                str(uuid.uuid4())
            )
        )

        stored = redis_client.hgetall(
            get_otp_key(self.delivery_id)
        )

        self.assertEqual(stored["state"], "reserved")

    def test_consumed_otp_cannot_be_reused(self):
        result = generate_confirmation_otp(self.delivery_id)

        self.assertTrue(
            reserve_confirmation_otp(
                self.delivery_id,
                result["otp"],
                self.reservation_id
            )
        )

        self.assertTrue(
            consume_confirmation_otp(
                self.delivery_id,
                self.reservation_id
            )
        )

        self.assertFalse(
            reserve_confirmation_otp(
                self.delivery_id,
                result["otp"],
                str(uuid.uuid4())
            )
        )


if __name__ == "__main__":
    unittest.main()
