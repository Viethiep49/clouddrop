from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


# ============== Base Response ==============

class BaseResponse(BaseModel):
    success: bool = True


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseResponse):
    success: bool = False
    error: ErrorDetail


# ============== Upload Schemas ==============

class UploadInitRequest(BaseModel):
    filename: str = Field(..., min_length=1, max_length=255)
    size_bytes: int = Field(..., gt=0)
    mime_type: str = Field(..., min_length=1)
    expires_in_days: Optional[int] = Field(default=7, ge=1, le=30)
    password: Optional[str] = Field(default=None, min_length=4, max_length=100)

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, v: str) -> str:
        # Remove path separators
        v = v.replace("/", "_").replace("\\", "_")
        return v.strip()


class UploadInitData(BaseModel):
    file_id: str
    upload_url: str
    upload_fields: dict[str, Any] = Field(default_factory=dict)
    expires_at: datetime


class UploadInitResponse(BaseResponse):
    data: UploadInitData


class UploadCompleteRequest(BaseModel):
    file_id: str


class UploadCompleteData(BaseModel):
    file_id: str
    share_url: str
    short_code: str
    expires_at: datetime
    delete_token: str


class UploadCompleteResponse(BaseResponse):
    data: UploadCompleteData


# ============== File Schemas ==============

class FileInfoData(BaseModel):
    file_id: str
    filename: str
    size_bytes: int
    mime_type: str
    upload_date: datetime
    expires_at: datetime
    download_count: int
    is_password_protected: bool
    is_previewable: bool = False


class FileInfoResponse(BaseResponse):
    data: FileInfoData


class DownloadData(BaseModel):
    download_url: str
    filename: str
    expires_at: datetime


class DownloadResponse(BaseResponse):
    data: DownloadData


class PreviewData(BaseModel):
    preview_url: str
    filename: str
    mime_type: str
    expires_at: datetime
    is_previewable: bool = True


class PreviewResponse(BaseResponse):
    data: PreviewData


class VerifyPasswordRequest(BaseModel):
    password: str


class VerifyPasswordData(BaseModel):
    valid: bool
    token: Optional[str] = None


class VerifyPasswordResponse(BaseResponse):
    data: VerifyPasswordData


class DeleteResponse(BaseResponse):
    message: str = "File deleted successfully"


# ============== Health Check ==============

class HealthData(BaseModel):
    status: str = "healthy"
    version: str
    timestamp: datetime


class HealthResponse(BaseResponse):
    data: HealthData


# ============== Analytics ==============

class FileStatItem(BaseModel):
    file_id: str
    filename: str
    download_count: Optional[int] = None
    upload_date: Optional[str] = None
    size_bytes: int


class StatsData(BaseModel):
    total_files: int
    active_files: int
    pending_files: int
    expired_files: int
    deleted_files: int
    total_downloads: int
    total_size_bytes: int
    top_downloads: list[FileStatItem]
    recent_uploads: list[FileStatItem]


class StatsResponse(BaseResponse):
    data: StatsData
