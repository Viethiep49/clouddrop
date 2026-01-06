from datetime import datetime, timezone
from typing import Optional

import boto3
from botocore.exceptions import ClientError

from app.config import get_settings
from app.models.file import FileModel, FileStatus

settings = get_settings()


class DynamoService:
    def __init__(self):
        client_kwargs = {
            "service_name": "dynamodb",
            "region_name": settings.aws_region,
        }

        if settings.dynamodb_endpoint_url:
            client_kwargs["endpoint_url"] = settings.dynamodb_endpoint_url

        if settings.aws_access_key_id and settings.aws_secret_access_key:
            client_kwargs["aws_access_key_id"] = settings.aws_access_key_id
            client_kwargs["aws_secret_access_key"] = settings.aws_secret_access_key

        self.dynamodb = boto3.resource(**client_kwargs)
        self.table = self.dynamodb.Table(settings.dynamodb_table_name)

    def create_file(self, file_model: FileModel) -> bool:
        """Create a new file record in DynamoDB."""
        try:
            self.table.put_item(Item=file_model.to_dynamo_item())
            return True
        except ClientError:
            return False

    def get_file_by_id(self, file_id: str) -> Optional[FileModel]:
        """Get a file by its ID."""
        try:
            response = self.table.get_item(Key={"file_id": file_id})
            if "Item" not in response:
                return None
            return FileModel.from_dynamo_item(response["Item"])
        except ClientError:
            return None

    def get_file_by_short_code(self, short_code: str) -> Optional[FileModel]:
        """Get a file by its short code using GSI."""
        try:
            response = self.table.query(
                IndexName="shortcode-index",
                KeyConditionExpression="short_code = :sc",
                ExpressionAttributeValues={":sc": short_code},
            )
            if not response.get("Items"):
                return None
            return FileModel.from_dynamo_item(response["Items"][0])
        except ClientError:
            return None

    def update_file_status(self, file_id: str, status: FileStatus) -> bool:
        """Update the status of a file."""
        try:
            self.table.update_item(
                Key={"file_id": file_id},
                UpdateExpression="SET #status = :status",
                ExpressionAttributeNames={"#status": "status"},
                ExpressionAttributeValues={":status": status.value},
            )
            return True
        except ClientError:
            return False

    def increment_download_count(self, file_id: str) -> bool:
        """Increment the download count of a file."""
        try:
            self.table.update_item(
                Key={"file_id": file_id},
                UpdateExpression="SET download_count = download_count + :inc",
                ExpressionAttributeValues={":inc": 1},
            )
            return True
        except ClientError:
            return False

    def delete_file(self, file_id: str) -> bool:
        """Delete a file record from DynamoDB."""
        try:
            self.table.delete_item(Key={"file_id": file_id})
            return True
        except ClientError:
            return False

    def get_expired_files(self, limit: int = 100) -> list[FileModel]:
        """Get files that are expired but still active."""
        now = datetime.now(timezone.utc).isoformat()
        try:
            response = self.table.query(
                IndexName="expire-index",
                KeyConditionExpression="#status = :status AND expire_date < :now",
                ExpressionAttributeNames={"#status": "status"},
                ExpressionAttributeValues={
                    ":status": FileStatus.ACTIVE.value,
                    ":now": now,
                },
                Limit=limit,
            )
            return [FileModel.from_dynamo_item(item) for item in response.get("Items", [])]
        except ClientError:
            return []

    def get_stats(self) -> dict:
        """Get basic statistics about files."""
        try:
            # Scan table to get all files (ok for small scale demo)
            response = self.table.scan(
                Select="ALL_ATTRIBUTES",
            )
            items = response.get("Items", [])

            # Handle pagination if needed
            while "LastEvaluatedKey" in response:
                response = self.table.scan(
                    Select="ALL_ATTRIBUTES",
                    ExclusiveStartKey=response["LastEvaluatedKey"],
                )
                items.extend(response.get("Items", []))

            # Calculate stats
            total_files = len(items)
            active_files = sum(1 for i in items if i.get("status") == FileStatus.ACTIVE.value)
            pending_files = sum(1 for i in items if i.get("status") == FileStatus.PENDING.value)
            expired_files = sum(1 for i in items if i.get("status") == FileStatus.EXPIRED.value)
            deleted_files = sum(1 for i in items if i.get("status") == FileStatus.DELETED.value)
            total_downloads = sum(int(i.get("download_count", 0)) for i in items)
            total_size = sum(int(i.get("size_bytes", 0)) for i in items if i.get("status") == FileStatus.ACTIVE.value)

            # Get top downloaded files
            active_items = [i for i in items if i.get("status") == FileStatus.ACTIVE.value]
            top_downloads = sorted(
                active_items,
                key=lambda x: int(x.get("download_count", 0)),
                reverse=True,
            )[:5]

            # Get recent uploads
            recent_uploads = sorted(
                active_items,
                key=lambda x: x.get("upload_date", ""),
                reverse=True,
            )[:5]

            return {
                "total_files": total_files,
                "active_files": active_files,
                "pending_files": pending_files,
                "expired_files": expired_files,
                "deleted_files": deleted_files,
                "total_downloads": total_downloads,
                "total_size_bytes": total_size,
                "top_downloads": [
                    {
                        "file_id": f.get("file_id"),
                        "filename": f.get("original_name"),
                        "download_count": int(f.get("download_count", 0)),
                        "size_bytes": int(f.get("size_bytes", 0)),
                    }
                    for f in top_downloads
                ],
                "recent_uploads": [
                    {
                        "file_id": f.get("file_id"),
                        "filename": f.get("original_name"),
                        "upload_date": f.get("upload_date"),
                        "size_bytes": int(f.get("size_bytes", 0)),
                    }
                    for f in recent_uploads
                ],
            }
        except ClientError:
            return {
                "total_files": 0,
                "active_files": 0,
                "pending_files": 0,
                "expired_files": 0,
                "deleted_files": 0,
                "total_downloads": 0,
                "total_size_bytes": 0,
                "top_downloads": [],
                "recent_uploads": [],
            }


# Singleton instance
_dynamo_service: Optional[DynamoService] = None


def get_dynamo_service() -> DynamoService:
    global _dynamo_service
    if _dynamo_service is None:
        _dynamo_service = DynamoService()
    return _dynamo_service
