from datetime import datetime, timedelta, timezone
from typing import Optional

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from app.config import get_settings

settings = get_settings()


class S3Service:
    def __init__(self):
        config = Config(signature_version="s3v4")
        client_kwargs = {
            "service_name": "s3",
            "region_name": settings.aws_region,
            "config": config,
        }

        if settings.s3_endpoint_url:
            client_kwargs["endpoint_url"] = settings.s3_endpoint_url

        if settings.aws_access_key_id and settings.aws_secret_access_key:
            client_kwargs["aws_access_key_id"] = settings.aws_access_key_id
            client_kwargs["aws_secret_access_key"] = settings.aws_secret_access_key

        self.client = boto3.client(**client_kwargs)
        self.bucket_name = settings.s3_bucket_name

    def generate_upload_url(
        self,
        file_id: str,
        filename: str,
        mime_type: str,
        expires_in: int = settings.upload_url_expiry,
    ) -> tuple[str, dict, datetime]:
        """
        Generate a pre-signed URL for uploading a file directly to S3.

        Returns:
            tuple: (upload_url, upload_fields, expires_at)
        """
        s3_key = f"uploads/{file_id}/{filename}"
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

        # Generate pre-signed POST URL
        response = self.client.generate_presigned_post(
            Bucket=self.bucket_name,
            Key=s3_key,
            Fields={
                "Content-Type": mime_type,
            },
            Conditions=[
                {"Content-Type": mime_type},
                ["content-length-range", 1, settings.max_file_size],
            ],
            ExpiresIn=expires_in,
        )

        return response["url"], response["fields"], expires_at

    def generate_download_url(
        self,
        s3_key: str,
        filename: str,
        expires_in: int = settings.download_url_expiry,
    ) -> tuple[str, datetime]:
        """
        Generate a pre-signed URL for downloading a file from S3.

        Returns:
            tuple: (download_url, expires_at)
        """
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

        url = self.client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self.bucket_name,
                "Key": s3_key,
                "ResponseContentDisposition": f'attachment; filename="{filename}"',
            },
            ExpiresIn=expires_in,
        )

        return url, expires_at

    def generate_preview_url(
        self,
        s3_key: str,
        mime_type: str,
        expires_in: int = settings.download_url_expiry,
    ) -> tuple[str, datetime]:
        """
        Generate a pre-signed URL for previewing a file (inline display).

        Returns:
            tuple: (preview_url, expires_at)
        """
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

        url = self.client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self.bucket_name,
                "Key": s3_key,
                "ResponseContentType": mime_type,
                "ResponseContentDisposition": "inline",
            },
            ExpiresIn=expires_in,
        )

        return url, expires_at

    def file_exists(self, s3_key: str) -> bool:
        """Check if a file exists in S3."""
        try:
            self.client.head_object(Bucket=self.bucket_name, Key=s3_key)
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return False
            raise

    def get_file_size(self, s3_key: str) -> Optional[int]:
        """Get the size of a file in S3."""
        try:
            response = self.client.head_object(Bucket=self.bucket_name, Key=s3_key)
            return response["ContentLength"]
        except ClientError:
            return None

    def delete_file(self, s3_key: str) -> bool:
        """Delete a file from S3."""
        try:
            self.client.delete_object(Bucket=self.bucket_name, Key=s3_key)
            return True
        except ClientError:
            return False


# Singleton instance
_s3_service: Optional[S3Service] = None


def get_s3_service() -> S3Service:
    global _s3_service
    if _s3_service is None:
        _s3_service = S3Service()
    return _s3_service
