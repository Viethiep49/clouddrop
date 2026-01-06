import os
import pytest
from unittest.mock import MagicMock, patch

# Set test environment variables before importing app modules
os.environ["AWS_ACCESS_KEY_ID"] = "testing"
os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
os.environ["AWS_REGION"] = "us-east-1"
os.environ["S3_BUCKET_NAME"] = "test-bucket"
os.environ["DYNAMODB_TABLE_NAME"] = "test-table"
os.environ["SECRET_KEY"] = "test-secret-key"

from fastapi.testclient import TestClient
from moto import mock_aws

from app.main import app
from app.config import Settings, get_settings


@pytest.fixture
def test_settings():
    """Override settings for testing."""
    return Settings(
        debug=True,
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
        aws_region="us-east-1",
        s3_bucket_name="test-bucket",
        dynamodb_table_name="test-table",
        secret_key="test-secret-key",
        frontend_url="http://localhost:5173",
    )


@pytest.fixture
def client(test_settings):
    """Create test client with overridden settings."""
    app.dependency_overrides[get_settings] = lambda: test_settings
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def mock_s3():
    """Mock S3 service."""
    with mock_aws():
        import boto3
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket="test-bucket")
        yield s3


@pytest.fixture
def mock_dynamodb():
    """Mock DynamoDB service."""
    with mock_aws():
        import boto3
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        table = dynamodb.create_table(
            TableName="test-table",
            KeySchema=[
                {"AttributeName": "file_id", "KeyType": "HASH"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "file_id", "AttributeType": "S"},
                {"AttributeName": "short_code", "AttributeType": "S"},
                {"AttributeName": "status", "AttributeType": "S"},
                {"AttributeName": "expire_date", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "shortcode-index",
                    "KeySchema": [
                        {"AttributeName": "short_code", "KeyType": "HASH"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "expire-index",
                    "KeySchema": [
                        {"AttributeName": "status", "KeyType": "HASH"},
                        {"AttributeName": "expire_date", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()
        yield table


@pytest.fixture
def sample_file_data():
    """Sample file data for testing."""
    return {
        "filename": "test-file.pdf",
        "size_bytes": 1024,
        "mime_type": "application/pdf",
        "expires_in_days": 7,
    }
