import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch

from app.models.file import FileModel, FileStatus
from app.utils.security import hash_password, verify_password, generate_delete_token, hash_ip
from app.utils.shortcode import generate_short_code, generate_file_id
from app.utils.validators import (
    validate_file_size,
    validate_filename,
    validate_mime_type,
    ValidationError,
)


class TestSecurityUtils:
    """Tests for security utilities."""

    def test_hash_password(self):
        """Test password hashing."""
        password = "test-password-123"
        hashed = hash_password(password)

        assert hashed != password
        assert hashed.startswith("$2b$")

    def test_verify_password_correct(self):
        """Test password verification with correct password."""
        password = "test-password-123"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """Test password verification with incorrect password."""
        password = "test-password-123"
        hashed = hash_password(password)

        assert verify_password("wrong-password", hashed) is False

    def test_generate_delete_token(self):
        """Test delete token generation."""
        token1 = generate_delete_token()
        token2 = generate_delete_token()

        assert len(token1) > 20
        assert token1 != token2

    def test_hash_ip(self):
        """Test IP hashing."""
        ip1 = "192.168.1.1"
        ip2 = "192.168.1.2"

        hash1 = hash_ip(ip1)
        hash2 = hash_ip(ip2)

        assert hash1 != ip1
        assert hash1 != hash2
        assert len(hash1) == 16


class TestShortcodeUtils:
    """Tests for shortcode utilities."""

    def test_generate_short_code_default_length(self):
        """Test short code generation with default length."""
        code = generate_short_code()

        assert len(code) == 8
        assert code.isalnum()

    def test_generate_short_code_custom_length(self):
        """Test short code generation with custom length."""
        code = generate_short_code(length=12)

        assert len(code) == 12

    def test_generate_short_code_unique(self):
        """Test short code uniqueness."""
        codes = [generate_short_code() for _ in range(100)]

        assert len(set(codes)) == 100

    def test_generate_file_id(self):
        """Test file ID generation."""
        file_id = generate_file_id()

        assert len(file_id) == 22  # shortuuid default length


class TestValidators:
    """Tests for validation utilities."""

    def test_validate_file_size_valid(self):
        """Test file size validation with valid size."""
        validate_file_size(1024 * 1024)  # 1MB

    def test_validate_file_size_too_large(self):
        """Test file size validation with too large size."""
        with pytest.raises(ValidationError) as exc_info:
            validate_file_size(200 * 1024 * 1024)  # 200MB

        assert exc_info.value.code == "FILE_TOO_LARGE"

    def test_validate_file_size_zero(self):
        """Test file size validation with zero size."""
        with pytest.raises(ValidationError) as exc_info:
            validate_file_size(0)

        assert exc_info.value.code == "INVALID_FILE_SIZE"

    def test_validate_filename_valid(self):
        """Test filename validation with valid filename."""
        validate_filename("test-file.pdf")
        validate_filename("my document (1).docx")

    def test_validate_filename_path_traversal(self):
        """Test filename validation with path traversal."""
        with pytest.raises(ValidationError) as exc_info:
            validate_filename("../../../etc/passwd")

        assert exc_info.value.code == "INVALID_FILENAME"

    def test_validate_filename_blocked_extension(self):
        """Test filename validation with blocked extension."""
        with pytest.raises(ValidationError) as exc_info:
            validate_filename("malware.exe")

        assert exc_info.value.code == "INVALID_FILE_TYPE"

    def test_validate_mime_type_valid(self):
        """Test MIME type validation with valid type."""
        validate_mime_type("application/pdf")
        validate_mime_type("image/png")

    def test_validate_mime_type_blocked(self):
        """Test MIME type validation with blocked type."""
        with pytest.raises(ValidationError) as exc_info:
            validate_mime_type("application/x-msdownload")

        assert exc_info.value.code == "INVALID_FILE_TYPE"


class TestFileModel:
    """Tests for FileModel."""

    def test_to_dynamo_item(self):
        """Test conversion to DynamoDB item."""
        now = datetime.now(timezone.utc)
        expire = now + timedelta(days=7)

        file_model = FileModel(
            file_id="test-id",
            original_name="test.pdf",
            size_bytes=1024,
            mime_type="application/pdf",
            s3_key="uploads/test-id/test.pdf",
            upload_date=now,
            expire_date=expire,
            status=FileStatus.ACTIVE,
            short_code="abc12345",
        )

        item = file_model.to_dynamo_item()

        assert item["file_id"] == "test-id"
        assert item["original_name"] == "test.pdf"
        assert item["status"] == "active"
        assert "password_hash" not in item

    def test_from_dynamo_item(self):
        """Test creation from DynamoDB item."""
        now = datetime.now(timezone.utc)
        expire = now + timedelta(days=7)

        item = {
            "file_id": "test-id",
            "original_name": "test.pdf",
            "size_bytes": 1024,
            "mime_type": "application/pdf",
            "s3_key": "uploads/test-id/test.pdf",
            "upload_date": now.isoformat(),
            "expire_date": expire.isoformat(),
            "status": "active",
            "download_count": 5,
            "short_code": "abc12345",
        }

        file_model = FileModel.from_dynamo_item(item)

        assert file_model.file_id == "test-id"
        assert file_model.download_count == 5
        assert file_model.status == "active"


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/api/v1/health")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["status"] == "healthy"
