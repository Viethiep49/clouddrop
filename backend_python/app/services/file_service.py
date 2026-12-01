from datetime import datetime, timedelta, timezone
from typing import Optional

from app.config import get_settings
from app.models.file import FileModel, FileStatus
from app.models.schemas import (
    DownloadData,
    FileInfoData,
    PreviewData,
    UploadCompleteData,
    UploadInitData,
    VerifyPasswordData,
)

# Previewable MIME types
PREVIEWABLE_MIME_TYPES = {
    # Images
    "image/jpeg",
    "image/png",
    "image/gif",
    "image/webp",
    "image/svg+xml",
    "image/bmp",
    # PDF
    "application/pdf",
    # Text
    "text/plain",
    "text/html",
    "text/css",
    "text/javascript",
    "application/json",
    "application/xml",
    # Video
    "video/mp4",
    "video/webm",
    # Audio
    "audio/mpeg",
    "audio/wav",
    "audio/ogg",
}
from app.services.dynamo_service import DynamoService, get_dynamo_service
from app.services.s3_service import S3Service, get_s3_service
from app.utils import (
    create_access_token,
    generate_delete_token,
    generate_file_id,
    generate_short_code,
    hash_ip,
    hash_password,
    verify_access_token,
    verify_password,
)

settings = get_settings()


class FileServiceError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class FileService:
    def __init__(
        self,
        s3_service: Optional[S3Service] = None,
        dynamo_service: Optional[DynamoService] = None,
    ):
        self.s3 = s3_service or get_s3_service()
        self.dynamo = dynamo_service or get_dynamo_service()

    def init_upload(
        self,
        filename: str,
        size_bytes: int,
        mime_type: str,
        expires_in_days: int,
        password: Optional[str] = None,
        uploader_ip: Optional[str] = None,
    ) -> UploadInitData:
        """Initialize file upload and return pre-signed URL."""
        file_id = generate_file_id()
        short_code = generate_short_code()
        s3_key = f"uploads/{file_id}/{filename}"

        # Calculate expiry
        upload_date = datetime.now(timezone.utc)
        expire_date = upload_date + timedelta(days=expires_in_days)

        # Hash password if provided
        password_hash = hash_password(password) if password else None

        # Hash IP if provided
        ip_hash = hash_ip(uploader_ip) if uploader_ip else None

        # Create file model with pending status
        file_model = FileModel(
            file_id=file_id,
            original_name=filename,
            size_bytes=size_bytes,
            mime_type=mime_type,
            s3_key=s3_key,
            upload_date=upload_date,
            expire_date=expire_date,
            status=FileStatus.PENDING,
            download_count=0,
            password_hash=password_hash,
            uploader_ip_hash=ip_hash,
            short_code=short_code,
        )

        # Save to DynamoDB
        if not self.dynamo.create_file(file_model):
            raise FileServiceError("DB_ERROR", "Failed to create file record", 500)

        # Generate pre-signed upload URL
        upload_url, upload_fields, expires_at = self.s3.generate_upload_url(
            file_id=file_id,
            filename=filename,
            mime_type=mime_type,
        )

        return UploadInitData(
            file_id=file_id,
            upload_url=upload_url,
            upload_fields=upload_fields,
            expires_at=expires_at,
        )

    def complete_upload(self, file_id: str) -> UploadCompleteData:
        """Complete file upload and generate share link."""
        # Get file record
        file_model = self.dynamo.get_file_by_id(file_id)
        if not file_model:
            raise FileServiceError("FILE_NOT_FOUND", "File not found", 404)

        if file_model.status != FileStatus.PENDING:
            raise FileServiceError("INVALID_STATUS", "File upload already completed", 400)

        # Verify file exists in S3
        if not self.s3.file_exists(file_model.s3_key):
            raise FileServiceError("UPLOAD_INCOMPLETE", "File not uploaded to storage", 400)

        # Generate delete token
        delete_token = generate_delete_token()

        # Update file status to active
        file_model.status = FileStatus.ACTIVE
        file_model.delete_token = delete_token

        # Update in DynamoDB
        if not self.dynamo.update_file_status(file_id, FileStatus.ACTIVE):
            raise FileServiceError("DB_ERROR", "Failed to update file status", 500)

        # Build share URL
        share_url = f"{settings.frontend_url}/s/{file_model.short_code}"

        return UploadCompleteData(
            file_id=file_id,
            share_url=share_url,
            short_code=file_model.short_code,
            expires_at=file_model.expire_date,
            delete_token=delete_token,
        )

    def get_file_info(self, file_id: str) -> FileInfoData:
        """Get file metadata."""
        file_model = self.dynamo.get_file_by_id(file_id)
        if not file_model:
            raise FileServiceError("FILE_NOT_FOUND", "File not found", 404)

        self._check_file_validity(file_model)

        return FileInfoData(
            file_id=file_model.file_id,
            filename=file_model.original_name,
            size_bytes=file_model.size_bytes,
            mime_type=file_model.mime_type,
            upload_date=file_model.upload_date,
            expires_at=file_model.expire_date,
            download_count=file_model.download_count,
            is_password_protected=file_model.password_hash is not None,
            is_previewable=file_model.mime_type in PREVIEWABLE_MIME_TYPES,
        )

    def get_file_info_by_short_code(self, short_code: str) -> FileInfoData:
        """Get file metadata by short code."""
        file_model = self.dynamo.get_file_by_short_code(short_code)
        if not file_model:
            raise FileServiceError("FILE_NOT_FOUND", "File not found", 404)

        self._check_file_validity(file_model)

        return FileInfoData(
            file_id=file_model.file_id,
            filename=file_model.original_name,
            size_bytes=file_model.size_bytes,
            mime_type=file_model.mime_type,
            upload_date=file_model.upload_date,
            expires_at=file_model.expire_date,
            download_count=file_model.download_count,
            is_password_protected=file_model.password_hash is not None,
            is_previewable=file_model.mime_type in PREVIEWABLE_MIME_TYPES,
        )

    def verify_password(self, file_id: str, password: str) -> VerifyPasswordData:
        """Verify file password and return access token."""
        file_model = self.dynamo.get_file_by_id(file_id)
        if not file_model:
            raise FileServiceError("FILE_NOT_FOUND", "File not found", 404)

        self._check_file_validity(file_model)

        if not file_model.password_hash:
            raise FileServiceError("NO_PASSWORD", "File is not password protected", 400)

        if not verify_password(password, file_model.password_hash):
            return VerifyPasswordData(valid=False, token=None)

        # Generate access token
        token = create_access_token(file_id)
        return VerifyPasswordData(valid=True, token=token)

    def get_download_url(
        self,
        file_id: str,
        password: Optional[str] = None,
        access_token: Optional[str] = None,
    ) -> DownloadData:
        """Get pre-signed download URL."""
        file_model = self.dynamo.get_file_by_id(file_id)
        if not file_model:
            raise FileServiceError("FILE_NOT_FOUND", "File not found", 404)

        self._check_file_validity(file_model)

        # Check password protection
        if file_model.password_hash:
            # Try access token first
            if access_token and verify_access_token(access_token, file_id):
                pass  # Token valid, proceed
            elif password and verify_password(password, file_model.password_hash):
                pass  # Password valid, proceed
            else:
                raise FileServiceError(
                    "PASSWORD_REQUIRED",
                    "Password verification required",
                    401
                )

        # Generate download URL
        download_url, expires_at = self.s3.generate_download_url(
            s3_key=file_model.s3_key,
            filename=file_model.original_name,
        )

        # Increment download count
        self.dynamo.increment_download_count(file_id)

        return DownloadData(
            download_url=download_url,
            filename=file_model.original_name,
            expires_at=expires_at,
        )

    def get_preview_url(
        self,
        file_id: str,
        password: Optional[str] = None,
        access_token: Optional[str] = None,
    ) -> PreviewData:
        """Get pre-signed preview URL for a file."""
        file_model = self.dynamo.get_file_by_id(file_id)
        if not file_model:
            raise FileServiceError("FILE_NOT_FOUND", "File not found", 404)

        self._check_file_validity(file_model)

        # Check password protection
        if file_model.password_hash:
            if access_token and verify_access_token(access_token, file_id):
                pass
            elif password and verify_password(password, file_model.password_hash):
                pass
            else:
                raise FileServiceError(
                    "PASSWORD_REQUIRED",
                    "Password verification required",
                    401
                )

        # Check if file is previewable
        is_previewable = file_model.mime_type in PREVIEWABLE_MIME_TYPES

        if not is_previewable:
            raise FileServiceError(
                "NOT_PREVIEWABLE",
                f"File type {file_model.mime_type} is not previewable",
                400
            )

        # Generate preview URL
        preview_url, expires_at = self.s3.generate_preview_url(
            s3_key=file_model.s3_key,
            mime_type=file_model.mime_type,
        )

        return PreviewData(
            preview_url=preview_url,
            filename=file_model.original_name,
            mime_type=file_model.mime_type,
            expires_at=expires_at,
            is_previewable=True,
        )

    def is_previewable(self, mime_type: str) -> bool:
        """Check if a MIME type is previewable."""
        return mime_type in PREVIEWABLE_MIME_TYPES

    def delete_file(self, file_id: str, delete_token: str) -> bool:
        """Delete a file."""
        file_model = self.dynamo.get_file_by_id(file_id)
        if not file_model:
            raise FileServiceError("FILE_NOT_FOUND", "File not found", 404)

        if file_model.delete_token != delete_token:
            raise FileServiceError("INVALID_TOKEN", "Invalid delete token", 403)

        # Delete from S3
        self.s3.delete_file(file_model.s3_key)

        # Update status in DynamoDB
        self.dynamo.update_file_status(file_id, FileStatus.DELETED)

        return True

    def _check_file_validity(self, file_model: FileModel) -> None:
        """Check if file is valid (active and not expired)."""
        if file_model.status == FileStatus.DELETED:
            raise FileServiceError("FILE_DELETED", "File has been deleted", 410)

        if file_model.status == FileStatus.EXPIRED:
            raise FileServiceError("FILE_EXPIRED", "File has expired", 410)

        if file_model.status == FileStatus.PENDING:
            raise FileServiceError("FILE_PENDING", "File upload not completed", 400)

        # Check expiration
        if datetime.now(timezone.utc) > file_model.expire_date:
            # Mark as expired
            self.dynamo.update_file_status(file_model.file_id, FileStatus.EXPIRED)
            raise FileServiceError("FILE_EXPIRED", "File has expired", 410)


# Singleton instance
_file_service: Optional[FileService] = None


def get_file_service() -> FileService:
    global _file_service
    if _file_service is None:
        _file_service = FileService()
    return _file_service
