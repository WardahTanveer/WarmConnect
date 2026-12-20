import unittest
from uuid import uuid4

from backend.realtime.redis_client import redis_client
from backend.realtime.location_service import (
    LOCATION_TTL,
    get_location_key,
    update_delivery_location,
    get_delivery_location,
    delete_delivery_location,
)


class TestLocationService(unittest.TestCase):

    def setUp(self):
        self.delivery_id = f"TEST-{uuid4()}"
        self.key = get_location_key(self.delivery_id)

    def tearDown(self):
        redis_client.delete(self.key)

    def test_update_location(self):
        result = update_delivery_location(
            self.delivery_id,
            28.6139,
            77.2090,
        )

        self.assertEqual(result["delivery_id"], self.delivery_id)
        self.assertEqual(result["latitude"], "28.6139")
        self.assertEqual(result["longitude"], "77.209")
        self.assertEqual(result["expires_in"], LOCATION_TTL)
        self.assertIn("updated_at", result)

    def test_update_with_accuracy(self):
        result = update_delivery_location(
            self.delivery_id,
            28.6139,
            77.2090,
            12.5,
        )

        self.assertEqual(result["accuracy"], "12.5")

    def test_get_location(self):
        update_delivery_location(
            self.delivery_id,
            28.6139,
            77.2090,
        )

        result = get_delivery_location(self.delivery_id)

        self.assertIsNotNone(result)
        self.assertEqual(result["latitude"], "28.6139")
        self.assertEqual(result["longitude"], "77.209")

    def test_location_ttl(self):
        update_delivery_location(
            self.delivery_id,
            28.6139,
            77.2090,
        )

        ttl = redis_client.ttl(self.key)

        self.assertGreater(ttl, 0)
        self.assertLessEqual(ttl, LOCATION_TTL)

    def test_missing_location(self):
        self.assertIsNone(
            get_delivery_location(self.delivery_id)
        )

    def test_delete_location(self):
        update_delivery_location(
            self.delivery_id,
            28.6139,
            77.2090,
        )

        result = delete_delivery_location(self.delivery_id)

        self.assertTrue(result)
        self.assertIsNone(
            get_delivery_location(self.delivery_id)
        )

    def test_invalid_latitude(self):
        invalid_values = [91, -91, "28.6", True, float("nan")]

        for latitude in invalid_values:
            with self.subTest(latitude=latitude):
                with self.assertRaises(ValueError):
                    update_delivery_location(
                        self.delivery_id,
                        latitude,
                        77.2090,
                    )

    def test_invalid_longitude(self):
        invalid_values = [181, -181, "77.2", True, float("inf")]

        for longitude in invalid_values:
            with self.subTest(longitude=longitude):
                with self.assertRaises(ValueError):
                    update_delivery_location(
                        self.delivery_id,
                        28.6139,
                        longitude,
                    )

    def test_invalid_accuracy(self):
        invalid_values = [-1, "12", True, float("nan")]

        for accuracy in invalid_values:
            with self.subTest(accuracy=accuracy):
                with self.assertRaises(ValueError):
                    update_delivery_location(
                        self.delivery_id,
                        28.6139,
                        77.2090,
                        accuracy,
                    )

    def test_invalid_delivery_id(self):
        with self.assertRaises(ValueError):
            update_delivery_location("", 28.6139, 77.2090)

        with self.assertRaises(ValueError):
            get_delivery_location("")

        with self.assertRaises(ValueError):
            delete_delivery_location("")


if __name__ == "__main__":
    unittest.main()
