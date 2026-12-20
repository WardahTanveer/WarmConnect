
import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(BACKEND_ROOT / "functions" / "health")
)

from app import lambda_handler


def test_health_endpoint():
    response = lambda_handler({}, None)

    assert response["statusCode"] == 200

    body = json.loads(response["body"])

    assert body["success"] is True
    assert body["service"] == "warmconnect-api"
    assert body["message"] == "WarmConnect backend is running"
    assert "timestamp" in body


def test_health_response_headers():
    response = lambda_handler({}, None)

    assert response["headers"]["Content-Type"] == "application/json"

    assert (
        response["headers"]["Access-Control-Allow-Origin"]
        == "http://localhost:3000"
    )
