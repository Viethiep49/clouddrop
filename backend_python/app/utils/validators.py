from app.config import get_settings

settings = get_settings()

# Blocked MIME types (potentially dangerous)
BLOCKED_MIME_TYPES = {
    "application/x-msdownload",  # .exe
    "application/x-msdos-program",
    "application/x-executable",
    "application/x-sh",
    "application/x-shellscript",
}

# Blocked extensions
BLOCKED_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".sh", ".ps1",
    ".scr", ".pif", ".com", ".vbs", ".vbe",
    ".js", ".jse", ".ws", ".wsf", ".wsc",
    ".msc", ".msi", ".msp", ".hta",
}


class ValidationError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def validate_file_size(size_bytes: int) -> None:
    """Validate file size is within limits."""
    if size_bytes <= 0:
        raise ValidationError("INVALID_FILE_SIZE", "File size must be greater than 0")

    if size_bytes > settings.max_file_size:
        max_mb = settings.max_file_size // (1024 * 1024)
        raise ValidationError(
            "FILE_TOO_LARGE",
            f"File size exceeds {max_mb}MB limit"
        )


def validate_mime_type(mime_type: str) -> None:
    """Validate MIME type is allowed."""
    if mime_type.lower() in BLOCKED_MIME_TYPES:
        raise ValidationError(
            "INVALID_FILE_TYPE",
            "This file type is not allowed"
        )


def validate_filename(filename: str) -> None:
    """Validate filename is safe."""
    if not filename or len(filename) > 255:
        raise ValidationError(
            "INVALID_FILENAME",
            "Filename must be between 1 and 255 characters"
        )

    # Check extension
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext in BLOCKED_EXTENSIONS:
        raise ValidationError(
            "INVALID_FILE_TYPE",
            "This file type is not allowed"
        )

    # Check for path traversal attempts
    dangerous_patterns = ["..", "/", "\\", "\x00"]
    for pattern in dangerous_patterns:
        if pattern in filename:
            raise ValidationError(
                "INVALID_FILENAME",
                "Filename contains invalid characters"
            )


def validate_expiry_days(days: int) -> None:
    """Validate expiry days is within allowed range."""
    if days < settings.min_expiry_days or days > settings.max_expiry_days:
        raise ValidationError(
            "INVALID_EXPIRY",
            f"Expiry must be between {settings.min_expiry_days} and {settings.max_expiry_days} days"
        )


def validate_upload_request(filename: str, size_bytes: int, mime_type: str, expires_in_days: int) -> None:
    """Validate all upload parameters."""
    validate_filename(filename)
    validate_file_size(size_bytes)
    validate_mime_type(mime_type)
    validate_expiry_days(expires_in_days)
