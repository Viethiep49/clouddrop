from typing import Annotated, Optional

from fastapi import Depends, Header, Request

from app.services.file_service import FileService, get_file_service


def get_file_service_dep() -> FileService:
    return get_file_service()


FileServiceDep = Annotated[FileService, Depends(get_file_service_dep)]


def get_client_ip(request: Request) -> Optional[str]:
    """Extract client IP from request."""
    # Check for forwarded header (behind proxy)
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    # Direct connection
    if request.client:
        return request.client.host
    return None


ClientIP = Annotated[Optional[str], Depends(get_client_ip)]


def get_file_password(x_file_password: Optional[str] = Header(None)) -> Optional[str]:
    """Extract file password from header."""
    return x_file_password


FilePassword = Annotated[Optional[str], Depends(get_file_password)]


def get_access_token(x_access_token: Optional[str] = Header(None)) -> Optional[str]:
    """Extract access token from header."""
    return x_access_token


AccessToken = Annotated[Optional[str], Depends(get_access_token)]


def get_delete_token(x_delete_token: Optional[str] = Header(None)) -> Optional[str]:
    """Extract delete token from header."""
    return x_delete_token


DeleteToken = Annotated[Optional[str], Depends(get_delete_token)]
