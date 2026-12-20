import os
import boto3

import backend.config

DYNAMODB_ENDPOINT = os.getenv(
    "DYNAMODB_ENDPOINT",
    "http://localhost:8000",
)

REGION_NAME = "ap-south-1"

AWS_CONFIG = {
    "endpoint_url": DYNAMODB_ENDPOINT,
    "region_name": REGION_NAME,
    "aws_access_key_id": "local",
    "aws_secret_access_key": "local",
}

dynamodb = boto3.resource(
    "dynamodb",
    **AWS_CONFIG,
)

client = boto3.client(
    "dynamodb",
    **AWS_CONFIG,
)


def check_connection():
    response = client.list_tables()

    print("WarmConnect DynamoDB connected successfully!")
    print("Endpoint:", DYNAMODB_ENDPOINT)
    print("Existing tables:", response["TableNames"])


if __name__ == "__main__":
    check_connection()