
import json
from datetime import datetime, timezone


def lambda_handler(event, context):
    response = {
        "success": True,
        "message": "WarmConnect backend is running",
        "service": "warmconnect-api",
        "environment": "development",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "http://localhost:3000",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,OPTIONS",
        },
        "body": json.dumps(response),
    }
