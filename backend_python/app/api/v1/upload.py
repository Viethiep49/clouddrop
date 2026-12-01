from fastapi import APIRouter, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.deps import ClientIP, FileServiceDep
from app.models.schemas import (
    UploadCompleteRequest,
    UploadCompleteResponse,
    UploadInitRequest,
    UploadInitResponse,
)
from app.utils.validators import validate_upload_request

limiter = Limiter(key_func=get_remote_address)
router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("/init", response_model=UploadInitResponse)
@limiter.limit("20/minute")
async def init_upload(
    request: Request,
    body: UploadInitRequest,
    file_service: FileServiceDep,
    client_ip: ClientIP,
) -> UploadInitResponse:
    """
    Initialize file upload and get pre-signed URL.

    Returns a pre-signed URL for direct upload to S3.
    Rate limited to 20 requests per minute per IP.
    """
    # Validate request
    validate_upload_request(
        filename=body.filename,
        size_bytes=body.size_bytes,
        mime_type=body.mime_type,
        expires_in_days=body.expires_in_days or 7,
    )

    # Initialize upload
    data = file_service.init_upload(
        filename=body.filename,
        size_bytes=body.size_bytes,
        mime_type=body.mime_type,
        expires_in_days=body.expires_in_days or 7,
        password=body.password,
        uploader_ip=client_ip,
    )

    return UploadInitResponse(data=data)


@router.post("/complete", response_model=UploadCompleteResponse)
@limiter.limit("30/minute")
async def complete_upload(
    request: Request,
    body: UploadCompleteRequest,
    file_service: FileServiceDep,
) -> UploadCompleteResponse:
    """
    Complete file upload and get share link.

    Call this after successfully uploading the file to S3.
    Rate limited to 30 requests per minute per IP.
    """
    data = file_service.complete_upload(file_id=body.file_id)
    return UploadCompleteResponse(data=data)
