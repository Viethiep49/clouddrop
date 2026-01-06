import shortuuid

from app.config import get_settings

settings = get_settings()


def generate_short_code(length: int | None = None) -> str:
    """
    Generate a unique short code for share links.

    Uses shortuuid which generates URL-safe, unambiguous characters.
    Default length is 8 characters providing ~10^14 combinations.
    """
    if length is None:
        length = settings.short_code_length

    # shortuuid uses a 22-char alphabet by default
    # We generate a UUID and take first N characters
    code = shortuuid.uuid()[:length]
    return code


def generate_file_id() -> str:
    """Generate a unique file ID (full UUID)."""
    return shortuuid.uuid()
