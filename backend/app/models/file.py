from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class FileStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    EXPIRED = "expired"
    DELETED = "deleted"


class FileModel(BaseModel):
    file_id: str = Field(..., description="Unique identifier (UUID)")
    original_name: str = Field(..., description="Original filename")
    size_bytes: int = Field(..., description="File size in bytes")
    mime_type: str = Field(..., description="MIME type")
    s3_key: str = Field(..., description="S3 object key")
    upload_date: datetime = Field(..., description="Upload timestamp")
    expire_date: datetime = Field(..., description="Expiration timestamp")
    status: FileStatus = Field(default=FileStatus.PENDING, description="File status")
    download_count: int = Field(default=0, description="Number of downloads")
    password_hash: Optional[str] = Field(default=None, description="Bcrypt password hash")
    uploader_ip_hash: Optional[str] = Field(default=None, description="Hashed uploader IP")
    short_code: str = Field(..., description="Short code for share link")
    delete_token: Optional[str] = Field(default=None, description="Token for deletion")

    class Config:
        use_enum_values = True

    def to_dynamo_item(self) -> dict:
        """Convert to DynamoDB item format."""
        item = {
            "file_id": self.file_id,
            "original_name": self.original_name,
            "size_bytes": self.size_bytes,
            "mime_type": self.mime_type,
            "s3_key": self.s3_key,
            "upload_date": self.upload_date.isoformat(),
            "expire_date": self.expire_date.isoformat(),
            "status": self.status,
            "download_count": self.download_count,
            "short_code": self.short_code,
        }
        if self.password_hash:
            item["password_hash"] = self.password_hash
        if self.uploader_ip_hash:
            item["uploader_ip_hash"] = self.uploader_ip_hash
        if self.delete_token:
            item["delete_token"] = self.delete_token
        return item

    @classmethod
    def from_dynamo_item(cls, item: dict) -> "FileModel":
        """Create from DynamoDB item."""
        return cls(
            file_id=item["file_id"],
            original_name=item["original_name"],
            size_bytes=int(item["size_bytes"]),
            mime_type=item["mime_type"],
            s3_key=item["s3_key"],
            upload_date=datetime.fromisoformat(item["upload_date"]),
            expire_date=datetime.fromisoformat(item["expire_date"]),
            status=item["status"],
            download_count=int(item.get("download_count", 0)),
            password_hash=item.get("password_hash"),
            uploader_ip_hash=item.get("uploader_ip_hash"),
            short_code=item["short_code"],
            delete_token=item.get("delete_token"),
        )
