import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone, timedelta


class TestUploadInit:
    """Tests for POST /api/v1/upload/init endpoint."""

    def test_upload_init_success(self, client, sample_file_data):
        """Test successful upload initialization."""
        with patch("app.services.file_service.get_s3_service") as mock_s3, \
             patch("app.services.file_service.get_dynamo_service") as mock_dynamo:

            # Mock S3 service
            mock_s3_instance = MagicMock()
            mock_s3_instance.generate_upload_url.return_value = (
                "https://s3.amazonaws.com/test-bucket/upload",
                {"key": "value"},
                datetime.now(timezone.utc) + timedelta(minutes=15),
            )
            mock_s3.return_value = mock_s3_instance

            # Mock DynamoDB service
            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.create_file.return_value = True
            mock_dynamo.return_value = mock_dynamo_instance

            response = client.post("/api/v1/upload/init", json=sample_file_data)

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "file_id" in data["data"]
            assert "upload_url" in data["data"]

    def test_upload_init_file_too_large(self, client):
        """Test upload initialization with file too large."""
        data = {
            "filename": "large-file.zip",
            "size_bytes": 200 * 1024 * 1024,  # 200MB
            "mime_type": "application/zip",
        }

        response = client.post("/api/v1/upload/init", json=data)

        assert response.status_code == 400
        assert response.json()["error"]["code"] == "FILE_TOO_LARGE"

    def test_upload_init_invalid_filename(self, client):
        """Test upload initialization with invalid filename."""
        data = {
            "filename": "../../../etc/passwd",
            "size_bytes": 1024,
            "mime_type": "text/plain",
        }

        response = client.post("/api/v1/upload/init", json=data)

        assert response.status_code == 400

    def test_upload_init_blocked_extension(self, client):
        """Test upload initialization with blocked file extension."""
        data = {
            "filename": "malware.exe",
            "size_bytes": 1024,
            "mime_type": "application/x-msdownload",
        }

        response = client.post("/api/v1/upload/init", json=data)

        assert response.status_code == 400
        assert response.json()["error"]["code"] == "INVALID_FILE_TYPE"

    def test_upload_init_with_password(self, client, sample_file_data):
        """Test upload initialization with password protection."""
        with patch("app.services.file_service.get_s3_service") as mock_s3, \
             patch("app.services.file_service.get_dynamo_service") as mock_dynamo:

            mock_s3_instance = MagicMock()
            mock_s3_instance.generate_upload_url.return_value = (
                "https://s3.amazonaws.com/test-bucket/upload",
                {},
                datetime.now(timezone.utc) + timedelta(minutes=15),
            )
            mock_s3.return_value = mock_s3_instance

            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.create_file.return_value = True
            mock_dynamo.return_value = mock_dynamo_instance

            data = {**sample_file_data, "password": "secret123"}
            response = client.post("/api/v1/upload/init", json=data)

            assert response.status_code == 200


class TestUploadComplete:
    """Tests for POST /api/v1/upload/complete endpoint."""

    def test_upload_complete_success(self, client):
        """Test successful upload completion."""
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
                status=FileStatus.PENDING,
                short_code="abc12345",
            )

            mock_s3_instance = MagicMock()
            mock_s3_instance.file_exists.return_value = True
            mock_s3.return_value = mock_s3_instance

            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.get_file_by_id.return_value = mock_file
            mock_dynamo_instance.update_file_status.return_value = True
            mock_dynamo.return_value = mock_dynamo_instance

            response = client.post(
                "/api/v1/upload/complete",
                json={"file_id": "test-file-id"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "share_url" in data["data"]
            assert "delete_token" in data["data"]

    def test_upload_complete_file_not_found(self, client):
        """Test upload completion with non-existent file."""
        with patch("app.services.file_service.get_dynamo_service") as mock_dynamo:
            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.get_file_by_id.return_value = None
            mock_dynamo.return_value = mock_dynamo_instance

            response = client.post(
                "/api/v1/upload/complete",
                json={"file_id": "non-existent-id"}
            )

            assert response.status_code == 404
            assert response.json()["error"]["code"] == "FILE_NOT_FOUND"

    def test_upload_complete_file_not_in_s3(self, client):
        """Test upload completion when file not uploaded to S3."""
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
                status=FileStatus.PENDING,
                short_code="abc12345",
            )

            mock_s3_instance = MagicMock()
            mock_s3_instance.file_exists.return_value = False
            mock_s3.return_value = mock_s3_instance

            mock_dynamo_instance = MagicMock()
            mock_dynamo_instance.get_file_by_id.return_value = mock_file
            mock_dynamo.return_value = mock_dynamo_instance

            response = client.post(
                "/api/v1/upload/complete",
                json={"file_id": "test-file-id"}
            )

            assert response.status_code == 400
            assert response.json()["error"]["code"] == "UPLOAD_INCOMPLETE"
