import boto3

client = boto3.client(
    "dynamodb",
    endpoint_url="http://host.docker.internal:8000",
    region_name="ap-south-1",
    aws_access_key_id="local",
    aws_secret_access_key="local",
)

print(client.list_tables())
