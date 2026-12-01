import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone, timedelta


class TestGetFileInfo:
    """Tests for GET /api/v1/files/{file_id} endpoint."""

    def test_get_file_info_success(self, client):
        """Test successful file info retrieval."""
        with patch("app.services.file_service.get_dynamo_service") as mock_dynamo:
            from app.models.file import FileModel, FileStatus

            mock_file = FileModel(
                file_id="test-file-id",
                original_name="test.pdf",
                size_bytes=1024,
                mime_type="application/pdf",
                s3_key="uploads/test-file-id/test.pdf",
                upload_date=datetime.now(timezone.utc),
                expire_date=datetime.now(timezone.utc) + timedelta(days=7),
                status=FileStatus.ACTIVE,
                download_count=5,
                short_code="abc12345",
            )

            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.get_file_by_id.return_value = mock_file
            mock_dynamo.return_value = mock_dynamo_instance

            response = client.get("/api/v1/files/test-file-id")

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["data"]["filename"] == "test.pdf"
            assert data["data"]["size_bytes"] == 1024
            assert data["data"]["download_count"] == 5

    def test_get_file_info_not_found(self, client):
        """Test file info retrieval for non-existent file."""
        with patch("app.services.file_service.get_dynamo_service") as mock_dynamo:
            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.get_file_by_id.return_value = None
            mock_dynamo.return_value = mock_dynamo_instance

            response = client.get("/api/v1/files/non-existent-id")

            assert response.status_code == 404

    def test_get_file_info_expired(self, client):
        """Test file info retrieval for expired file."""
        with patch("app.services.file_service.get_dynamo_service") as mock_dynamo:
            from app.models.file import FileModel, FileStatus

            mock_file = FileModel(
                file_id="test-file-id",
                original_name="test.pdf",
                size_bytes=1024,
                mime_type="application/pdf",
                s3_key="uploads/test-file-id/test.pdf",
                upload_date=datetime.now(timezone.utc) - timedelta(days=10),
                expire_date=datetime.now(timezone.utc) - timedelta(days=3),
                status=FileStatus.ACTIVE,
                short_code="abc12345",
            )

            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.get_file_by_id.return_value = mock_file
            mock_dynamo_instance.update_file_status.return_value = True
            mock_dynamo.return_value = mock_dynamo_instance

            response = client.get("/api/v1/files/test-file-id")

            assert response.status_code == 410
            assert response.json()["error"]["code"] == "FILE_EXPIRED"


class TestDownload:
    """Tests for GET /api/v1/files/{file_id}/download endpoint."""

    def test_download_success(self, client):
        """Test successful download URL generation."""
        with patch("app.services.file_service.get_s3_service") as mock_s3, \
             patch("app.services.file_service.get_dynamo_service") as mock_dynamo:

            from app.models.file import FileModel, FileStatus

            mock_file = FileModel(
                file_id="test-file-id",
                original_name="test.pdf",
                size_bytes=1024,
                mime_type="application/pdf",
                s3_key="uploads/test-file-id/test.pdf",
                upload_date=datetime.now(timezone.utc),
                expire_date=datetime.now(timezone.utc) + timedelta(days=7),
                status=FileStatus.ACTIVE,
                short_code="abc12345",
            )

            mock_s3_instance = MagicMock()
            mock_s3_instance.generate_download_url.return_value = (
                "https://s3.amazonaws.com/test-bucket/download",
                datetime.now(timezone.utc) + timedelta(hours=1),
            )
            mock_s3.return_value = mock_s3_instance

            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.get_file_by_id.return_value = mock_file
            mock_dynamo_instance.increment_download_count.return_value = True
            mock_dynamo.return_value = mock_dynamo_instance

            response = client.get("/api/v1/files/test-file-id/download")

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "download_url" in data["data"]

    def test_download_password_required(self, client):
        """Test download with password-protected file."""
        with patch("app.services.file_service.get_dynamo_service") as mock_dynamo:
            from app.models.file import FileModel, FileStatus

            mock_file = FileModel(
                file_id="test-file-id",
                original_name="test.pdf",
                size_bytes=1024,
                mime_type="application/pdf",
                s3_key="uploads/test-file-id/test.pdf",
                upload_date=datetime.now(timezone.utc),
                expire_date=datetime.now(timezone.utc) + timedelta(days=7),
                status=FileStatus.ACTIVE,
                password_hash="$2b$12$...",  # Bcrypt hash
                short_code="abc12345",
            )

            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.get_file_by_id.return_value = mock_file
            mock_dynamo.return_value = mock_dynamo_instance

            response = client.get("/api/v1/files/test-file-id/download")

            assert response.status_code == 401
            assert response.json()["error"]["code"] == "PASSWORD_REQUIRED"


class TestVerifyPassword:
    """Tests for POST /api/v1/files/{file_id}/verify endpoint."""

    def test_verify_password_success(self, client):
        """Test successful password verification."""
        with patch("app.services.file_service.get_dynamo_service") as mock_dynamo, \
             patch("app.utils.security.verify_password") as mock_verify:

            from app.models.file import FileModel, FileStatus

            mock_file = FileModel(
                file_id="test-file-id",
                original_name="test.pdf",
                size_bytes=1024,
                mime_type="application/pdf",
                s3_key="uploads/test-file-id/test.pdf",
                upload_date=datetime.now(timezone.utc),
                expire_date=datetime.now(timezone.utc) + timedelta(days=7),
                status=FileStatus.ACTIVE,
                password_hash="$2b$12$hashedpassword",
                short_code="abc12345",
            )

            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.get_file_by_id.return_value = mock_file
            mock_dynamo.return_value = mock_dynamo_instance

            mock_verify.return_value = True

            response = client.post(
                "/api/v1/files/test-file-id/verify",
                json={"password": "correct-password"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["data"]["valid"] is True
            assert "token" in data["data"]

    def test_verify_password_invalid(self, client):
        """Test invalid password verification."""
        with patch("app.services.file_service.get_dynamo_service") as mock_dynamo, \
             patch("app.utils.security.verify_password") as mock_verify:

            from app.models.file import FileModel, FileStatus

            mock_file = FileModel(
                file_id="test-file-id",
                original_name="test.pdf",
                size_bytes=1024,
                mime_type="application/pdf",
                s3_key="uploads/test-file-id/test.pdf",
                upload_date=datetime.now(timezone.utc),
                expire_date=datetime.now(timezone.utc) + timedelta(days=7),
                status=FileStatus.ACTIVE,
                password_hash="$2b$12$hashedpassword",
                short_code="abc12345",
            )

            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.get_file_by_id.return_value = mock_file
            mock_dynamo.return_value = mock_dynamo_instance

            mock_verify.return_value = False

            response = client.post(
                "/api/v1/files/test-file-id/verify",
                json={"password": "wrong-password"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["data"]["valid"] is False


class TestDeleteFile:
    """Tests for DELETE /api/v1/files/{file_id} endpoint."""

    def test_delete_file_success(self, client):
        """Test successful file deletion."""
        with patch("app.services.file_service.get_s3_service") as mock_s3, \
             patch("app.services.file_service.get_dynamo_service") as mock_dynamo:

            from app.models.file import FileModel, FileStatus

            mock_file = FileModel(
                file_id="test-file-id",
                original_name="test.pdf",
                size_bytes=1024,
                mime_type="application/pdf",
                s3_key="uploads/test-file-id/test.pdf",
                upload_date=datetime.now(timezone.utc),
                expire_date=datetime.now(timezone.utc) + timedelta(days=7),
                status=FileStatus.ACTIVE,
                short_code="abc12345",
                delete_token="valid-delete-token",
            )

            mock_s3_instance = MagicMock()
            mock_s3_instance.delete_file.return_value = True
            mock_s3.return_value = mock_s3_instance

            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.get_file_by_id.return_value = mock_file
            mock_dynamo_instance.update_file_status.return_value = True
            mock_dynamo.return_value = mock_dynamo_instance

            response = client.delete(
                "/api/v1/files/test-file-id",
                headers={"X-Delete-Token": "valid-delete-token"}
            )

            assert response.status_code == 200

    def test_delete_file_invalid_token(self, client):
        """Test file deletion with invalid token."""
        with patch("app.services.file_service.get_dynamo_service") as mock_dynamo:
            from app.models.file import FileModel, FileStatus

            mock_file = FileModel(
                file_id="test-file-id",
                original_name="test.pdf",
                size_bytes=1024,
                mime_type="application/pdf",
                s3_key="uploads/test-file-id/test.pdf",
                upload_date=datetime.now(timezone.utc),
                expire_date=datetime.now(timezone.utc) + timedelta(days=7),
                status=FileStatus.ACTIVE,
                short_code="abc12345",
                delete_token="valid-delete-token",
            )

            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.get_file_by_id.return_value = mock_file
            mock_dynamo.return_value = mock_dynamo_instance

            response = client.delete(
                "/api/v1/files/test-file-id",
                headers={"X-Delete-Token": "invalid-token"}
            )

            assert response.status_code == 403
