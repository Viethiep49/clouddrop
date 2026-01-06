import io

import qrcode
from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, StreamingResponse
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.deps import AccessToken, DeleteToken, FilePassword, FileServiceDep
from app.config import get_settings
from app.models.schemas import (
    DeleteResponse,
    DownloadResponse,
    FileInfoResponse,
    PreviewResponse,
    VerifyPasswordRequest,
    VerifyPasswordResponse,
)
from app.services.file_service import FileServiceError

settings = get_settings()
limiter = Limiter(key_func=get_remote_address)
router = APIRouter(prefix="/files", tags=["files"])


@router.get("/{file_id}", response_model=FileInfoResponse)
async def get_file_info(
    file_id: str,
    file_service: FileServiceDep,
) -> FileInfoResponse:
    """Get file metadata by file ID."""
    data = file_service.get_file_info(file_id=file_id)
    return FileInfoResponse(data=data)


@router.get("/{file_id}/download", response_model=DownloadResponse)
@limiter.limit("60/minute")
async def get_download_url(
    request: Request,
    file_id: str,
    file_service: FileServiceDep,
    password: FilePassword,
    access_token: AccessToken,
) -> DownloadResponse:
    """
    Get pre-signed download URL.

    For password-protected files, provide either:
    - X-File-Password header with the password
    - X-Access-Token header with a valid access token from /verify
    """
    data = file_service.get_download_url(
        file_id=file_id,
        password=password,
        access_token=access_token,
    )
    return DownloadResponse(data=data)


@router.get("/{file_id}/preview", response_model=PreviewResponse)
async def get_preview_url(
    file_id: str,
    file_service: FileServiceDep,
    password: FilePassword,
    access_token: AccessToken,
) -> PreviewResponse:
    """
    Get pre-signed preview URL for viewing file inline.

    Only works for previewable file types (images, PDFs, videos, etc.).
    For password-protected files, provide either:
    - X-File-Password header with the password
    - X-Access-Token header with a valid access token from /verify
    """
    data = file_service.get_preview_url(
        file_id=file_id,
        password=password,
        access_token=access_token,
    )
    return PreviewResponse(data=data)


@router.post("/{file_id}/verify", response_model=VerifyPasswordResponse)
@limiter.limit("10/minute")
async def verify_password(
    request: Request,
    file_id: str,
    body: VerifyPasswordRequest,
    file_service: FileServiceDep,
) -> VerifyPasswordResponse:
    """
    Verify password for a protected file.

    Returns an access token that can be used for subsequent download requests.
    Rate limited to 10 requests per minute per IP to prevent brute force.
    """
    data = file_service.verify_password(file_id=file_id, password=body.password)
    return VerifyPasswordResponse(data=data)


@router.delete("/{file_id}", response_model=DeleteResponse)
async def delete_file(
    file_id: str,
    file_service: FileServiceDep,
    delete_token: DeleteToken,
) -> DeleteResponse:
    """
    Delete a file.

    Requires the delete token that was provided when the upload was completed.
    """
    if not delete_token:
        raise FileServiceError("TOKEN_REQUIRED", "Delete token required", 400)

    file_service.delete_file(file_id=file_id, delete_token=delete_token)
    return DeleteResponse()


@router.get("/{file_id}/qrcode")
async def get_qr_code(
    file_id: str,
    file_service: FileServiceDep,
    size: int = 200,
) -> StreamingResponse:
    """
    Generate QR code for file share link.

    Returns a PNG image of the QR code.
    """
    # Verify file exists and is valid
    file_info = file_service.get_file_info(file_id=file_id)

    # Get the short code from the file
    file_model = file_service.dynamo.get_file_by_id(file_id)
    share_url = f"{settings.frontend_url}/s/{file_model.short_code}"

    # Generate QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(share_url)
    qr.make(fit=True)

    # Create image
    img = qr.make_image(fill_color="black", back_color="white")

    # Resize if needed
    if size != 200:
        img = img.resize((size, size))

    # Save to bytes buffer
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="image/png",
        headers={"Content-Disposition": f"inline; filename=qrcode-{file_id[:8]}.png"},
    )


# Short code endpoint
short_router = APIRouter(tags=["share"])


@short_router.get("/s/{short_code}")
async def redirect_short_code(
    short_code: str,
    file_service: FileServiceDep,
) -> RedirectResponse:
    """
    Redirect short code to download page.

    This endpoint verifies the file exists and redirects to the frontend download page.
    """
    # Verify file exists (will raise error if not found)
    file_info = file_service.get_file_info_by_short_code(short_code=short_code)

    # Redirect to frontend download page
    from app.config import get_settings
    settings = get_settings()
    return RedirectResponse(
        url=f"{settings.frontend_url}/download/{file_info.file_id}",
        status_code=302,
    )
