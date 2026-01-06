"""
Lambda function for cleaning up expired files.

This function runs on a schedule (e.g., daily via EventBridge) and:
1. Queries DynamoDB for expired files
2. Deletes the files from S3
3. Updates the file status in DynamoDB
"""

import os
import logging
from datetime import datetime, timezone
from typing import Any

import boto3
from botocore.exceptions import ClientError

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
S3_BUCKET = os.environ.get("S3_BUCKET_NAME", "clouddrop-files")
DYNAMODB_TABLE = os.environ.get("DYNAMODB_TABLE_NAME", "clouddrop-files")
AWS_REGION = os.environ.get("AWS_REGION", "ap-northeast-1")

# Initialize AWS clients
s3_client = boto3.client("s3", region_name=AWS_REGION)
dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
table = dynamodb.Table(DYNAMODB_TABLE)


def get_expired_files(limit: int = 100) -> list[dict]:
    """Query DynamoDB for expired files that are still active."""
    now = datetime.now(timezone.utc).isoformat()

    try:
        response = table.query(
            IndexName="expire-index",
            KeyConditionExpression="#status = :status AND expire_date < :now",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={
                ":status": "active",
                ":now": now,
            },
            Limit=limit,
        )
        return response.get("Items", [])
    except ClientError as e:
        logger.error(f"Error querying expired files: {e}")
        return []


def delete_s3_object(s3_key: str) -> bool:
    """Delete a file from S3."""
    try:
        s3_client.delete_object(Bucket=S3_BUCKET, Key=s3_key)
        logger.info(f"Deleted S3 object: {s3_key}")
        return True
    except ClientError as e:
        logger.error(f"Error deleting S3 object {s3_key}: {e}")
        return False


def update_file_status(file_id: str, status: str) -> bool:
    """Update the status of a file in DynamoDB."""
    try:
        table.update_item(
            Key={"file_id": file_id},
            UpdateExpression="SET #status = :status",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":status": status},
        )
        logger.info(f"Updated file {file_id} status to {status}")
        return True
    except ClientError as e:
        logger.error(f"Error updating file status {file_id}: {e}")
        return False


def cleanup_file(file_item: dict) -> bool:
    """Clean up a single expired file."""
    file_id = file_item.get("file_id")
    s3_key = file_item.get("s3_key")

    if not file_id or not s3_key:
        logger.warning(f"Invalid file item: {file_item}")
        return False

    logger.info(f"Processing expired file: {file_id}")

    # Delete from S3
    s3_deleted = delete_s3_object(s3_key)

    # Update status to expired (even if S3 delete fails)
    status_updated = update_file_status(file_id, "expired")

    return s3_deleted and status_updated


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """
    Lambda handler for cleanup function.

    Args:
        event: Lambda event (from EventBridge schedule)
        context: Lambda context

    Returns:
        dict with execution summary
    """
    logger.info("Starting cleanup of expired files")
    logger.info(f"Event: {event}")

    # Get expired files
    expired_files = get_expired_files()
    total_files = len(expired_files)
    logger.info(f"Found {total_files} expired files")

    if total_files == 0:
        return {
            "statusCode": 200,
            "body": {
                "message": "No expired files to clean up",
                "processed": 0,
                "succeeded": 0,
                "failed": 0,
            },
        }

    # Process each expired file
    succeeded = 0
    failed = 0

    for file_item in expired_files:
        try:
            if cleanup_file(file_item):
                succeeded += 1
            else:
                failed += 1
        except Exception as e:
            logger.error(f"Unexpected error processing file: {e}")
            failed += 1

    logger.info(f"Cleanup complete. Processed: {total_files}, Succeeded: {succeeded}, Failed: {failed}")

    return {
        "statusCode": 200,
        "body": {
            "message": "Cleanup completed",
            "processed": total_files,
            "succeeded": succeeded,
            "failed": failed,
        },
    }


# For local testing
if __name__ == "__main__":
    result = handler({}, None)
    print(result)
