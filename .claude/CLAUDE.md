# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

CloudDrop is a file sharing service on AWS using pre-signed URL upload pattern. Users upload files directly to S3, receive shareable links, files auto-expire.

## Build and Development Commands

### Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Run server
uvicorn app.main:app --reload

# Run all tests
pytest

# Run single test
pytest tests/test_upload.py::TestUploadInit::test_upload_init_success -v

# Lint
ruff check .
```

### Frontend
```bash
cd frontend
npm install

# Run dev server
npm run dev

# Type check and lint
npm run typecheck
npm run lint

# Build
npm run build
```

## Architecture

### Pre-signed URL Pattern
Files bypass the server entirely - client uploads/downloads directly to/from S3:

1. Client → Backend: Request pre-signed URL
2. Backend → DynamoDB: Create record (status: pending)
3. Backend → Client: Return S3 pre-signed URL
4. Client → S3: Direct binary upload
5. Client → Backend: Confirm completion
6. Backend → S3: Verify file exists
7. Backend → DynamoDB: Update status to active

### Service Layer (`backend/app/services/`)
- `s3_service.py`: Pre-signed URL generation (upload, download, preview)
- `dynamo_service.py`: File metadata CRUD, GSI queries, stats aggregation
- `file_service.py`: Business logic orchestrating S3 and DynamoDB services

### DynamoDB Schema
- **Table:** `clouddrop-files`
- **PK:** `file_id`
- **GSI `shortcode-index`:** Lookup by `short_code`
- **GSI `expire-index`:** Query by `status` + `expire_date` (for Lambda cleanup)

### Frontend Hooks (`frontend/src/hooks/`)
- `useUpload.ts`: Single file upload state machine
- `useMultiUpload.ts`: Multiple file upload with queue management
- `useDownload.ts`: File info loading, password verification, download

## API Endpoints

```
POST /api/v1/upload/init          # Get pre-signed upload URL (rate: 20/min)
POST /api/v1/upload/complete      # Confirm upload, get share link (rate: 30/min)
GET  /api/v1/files/{id}           # File metadata
GET  /api/v1/files/{id}/download  # Pre-signed download URL
GET  /api/v1/files/{id}/preview   # Pre-signed preview URL (inline)
GET  /api/v1/files/{id}/qrcode    # QR code PNG
POST /api/v1/files/{id}/verify    # Verify password, get JWT access token
DELETE /api/v1/files/{id}         # Delete (requires X-Delete-Token header)
GET  /api/v1/s/{short_code}       # Redirect to download page
GET  /api/v1/health               # Health check
GET  /api/v1/stats                # System statistics
```

## Key Patterns

### Password Protection Flow
1. File created with bcrypt-hashed password
2. Client calls `/verify` with password
3. Backend returns JWT access token (30 min expiry)
4. Client includes `X-Access-Token` header on download/preview requests

### Rate Limiting
Uses `slowapi` with `get_remote_address` key function. Configured in `upload.py` decorators.

### File Validation (`backend/app/utils/validators.py`)
- Blocked extensions: `.exe`, `.bat`, `.sh`, etc.
- Blocked MIME types: `application/x-msdownload`, etc.
- Max size: 100MB
- Path traversal prevention

## Constraints

- Max file: 100MB
- Max multi-upload: 10 files
- Expiry: 1-30 days
- Short codes: 8 characters
- Upload URL expiry: 15 min
- Download URL expiry: 1 hour
