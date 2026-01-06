import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from jose import jwt
from passlib.context import CryptContext

from app.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
settings = get_settings()


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def generate_delete_token() -> str:
    """Generate a secure random token for file deletion."""
    return secrets.token_urlsafe(settings.delete_token_length)


def hash_ip(ip_address: str) -> str:
    """Hash an IP address for privacy."""
    salted = f"{ip_address}:{settings.secret_key}"
    return hashlib.sha256(salted.encode()).hexdigest()[:16]


def create_access_token(file_id: str, expires_minutes: int = 30) -> str:
    """Create a JWT token for file access after password verification."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    payload = {
        "file_id": file_id,
        "exp": expire,
        "type": "access",
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def verify_access_token(token: str, file_id: str) -> bool:
    """Verify a JWT access token."""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        return payload.get("file_id") == file_id and payload.get("type") == "access"
    except Exception:
        return False
