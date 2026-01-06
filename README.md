# CloudDrop

File sharing service on AWS with pre-signed URL upload pattern.

## Tech Stack

**Backend:** Python 3.11 | FastAPI 0.109 | Boto3 1.34 | Pydantic 2.5 | Passlib (bcrypt) | python-jose (JWT) | slowapi (rate limiting)

**Frontend:** React 18 | TypeScript 5 | Vite 5 | TailwindCSS 3 | React Router 6 | Axios | react-dropzone | qrcode.react

**AWS:** S3 | DynamoDB | Lambda | EventBridge | EC2 (t2.micro) | CloudFront

**DevOps:** Docker | GitHub Actions | CloudFormation

## Architecture

```
                                    +------------------+
                                    |   CloudFront     |
                                    +--------+---------+
                                             |
                    +------------------------+------------------------+
                    |                                                 |
          +---------v---------+                             +---------v---------+
          |  S3 (Frontend)    |                             |  EC2 (Backend)    |
          |  Static React App |                             |  FastAPI + Docker |
          +-------------------+                             +---------+---------+
                                                                      |
                              +---------------------------------------+---------------------------------------+
                              |                                       |                                       |
                    +---------v---------+                   +---------v---------+                   +---------v---------+
                    |   S3 (Files)      |                   |   DynamoDB        |                   |   Lambda          |
                    |   Pre-signed URLs |                   |   File metadata   |                   |   Cleanup cron    |
                    +-------------------+                   +-------------------+                   +-------------------+
```

### Upload Flow

```
Client                          Backend                         S3                      DynamoDB
  |                                |                             |                          |
  |  POST /upload/init             |                             |                          |
  |  {filename, size, mime_type}   |                             |                          |
  |------------------------------->|                             |                          |
  |                                |  generate file_id           |                          |
  |                                |  generate short_code        |                          |
  |                                |  create pre-signed URL ---->|                          |
  |                                |                             |                          |
  |                                |  save metadata (pending) ---|------------------------->|
  |                                |                             |                          |
  |  {file_id, upload_url}         |                             |                          |
  |<-------------------------------|                             |                          |
  |                                |                             |                          |
  |  PUT upload_url (binary)       |                             |                          |
  |------------------------------------------------------------->|                          |
  |                                |                             |                          |
  |  POST /upload/complete         |                             |                          |
  |  {file_id}                     |                             |                          |
  |------------------------------->|                             |                          |
  |                                |  HEAD object (verify) ----->|                          |
  |                                |                             |                          |
  |                                |  update status (active) ----|------------------------->|
  |                                |                             |                          |
  |  {share_url, delete_token}     |                             |                          |
  |<-------------------------------|                             |                          |
```

### Download Flow

```
Client                          Backend                         S3                      DynamoDB
  |                                |                             |                          |
  |  GET /files/{id}               |                             |                          |
  |------------------------------->|                             |                          |
  |                                |  query metadata ------------|------------------------->|
  |                                |  check expiry               |                          |
  |  {filename, size, protected}   |                             |                          |
  |<-------------------------------|                             |                          |
  |                                |                             |                          |
  |  [if protected]                |                             |                          |
  |  POST /files/{id}/verify       |                             |                          |
  |  {password}                    |                             |                          |
  |------------------------------->|                             |                          |
  |                                |  verify bcrypt hash         |                          |
  |  {valid, access_token}         |                             |                          |
  |<-------------------------------|                             |                          |
  |                                |                             |                          |
  |  GET /files/{id}/download      |                             |                          |
  |  [X-Access-Token: ...]         |                             |                          |
  |------------------------------->|                             |                          |
  |                                |  create pre-signed URL ---->|                          |
  |                                |  increment download_count --|------------------------->|
  |  {download_url}                |                             |                          |
  |<-------------------------------|                             |                          |
  |                                |                             |                          |
  |  GET download_url              |                             |                          |
  |------------------------------------------------------------->|                          |
  |  <binary file>                 |                             |                          |
  |<-------------------------------------------------------------|                          |
```

## API Reference

### Upload

| Endpoint | Method | Rate Limit | Description |
|----------|--------|------------|-------------|
| `/api/v1/upload/init` | POST | 20/min | Initialize upload, returns pre-signed S3 URL |
| `/api/v1/upload/complete` | POST | 30/min | Confirm upload, returns share link |

**POST /upload/init**
```json
// Request
{
  "filename": "document.pdf",
  "size_bytes": 1048576,
  "mime_type": "application/pdf",
  "expires_in_days": 7,      // optional, 1-30
  "password": "secret"        // optional
}

// Response
{
  "success": true,
  "data": {
    "file_id": "abc123...",
    "upload_url": "https://s3.amazonaws.com/...",
    "upload_fields": {"key": "...", "policy": "...", ...},
    "expires_at": "2024-01-01T00:00:00Z"
  }
}
```

**POST /upload/complete**
```json
// Request
{"file_id": "abc123..."}

// Response
{
  "success": true,
  "data": {
    "file_id": "abc123...",
    "share_url": "https://clouddrop.example.com/s/XyZ12345",
    "short_code": "XyZ12345",
    "expires_at": "2024-01-08T00:00:00Z",
    "delete_token": "secret-token..."
  }
}
```

### Files

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/files/{id}` | GET | Get file metadata |
| `/api/v1/files/{id}/download` | GET | Get pre-signed download URL |
| `/api/v1/files/{id}/preview` | GET | Get pre-signed preview URL (inline) |
| `/api/v1/files/{id}/verify` | POST | Verify password, get access token |
| `/api/v1/files/{id}/qrcode` | GET | Get QR code PNG image |
| `/api/v1/files/{id}` | DELETE | Delete file (requires X-Delete-Token header) |
| `/api/v1/s/{short_code}` | GET | Redirect to download page |

### System

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/health` | GET | Health check |
| `/api/v1/stats` | GET | System statistics |

### Error Codes

| Code | HTTP | Description |
|------|------|-------------|
| FILE_NOT_FOUND | 404 | File does not exist |
| FILE_EXPIRED | 410 | File has expired |
| FILE_TOO_LARGE | 400 | Exceeds 100MB limit |
| INVALID_FILE_TYPE | 400 | Blocked file type |
| PASSWORD_REQUIRED | 401 | File is password protected |
| INVALID_PASSWORD | 401 | Wrong password |
| INVALID_TOKEN | 403 | Invalid delete token |
| RATE_LIMITED | 429 | Too many requests |

## Database Schema

### DynamoDB Table: `clouddrop-files`

**Primary Key:** `file_id` (String)

| Attribute | Type | Description |
|-----------|------|-------------|
| file_id | S | UUID |
| original_name | S | Original filename |
| size_bytes | N | File size |
| mime_type | S | MIME type |
| s3_key | S | S3 object key |
| upload_date | S | ISO timestamp |
| expire_date | S | ISO timestamp |
| status | S | pending/active/expired/deleted |
| download_count | N | Download counter |
| password_hash | S | Bcrypt hash (optional) |
| short_code | S | 8-char share code |
| delete_token | S | Deletion token |

**GSI: shortcode-index**
- Partition Key: `short_code`

**GSI: expire-index**
- Partition Key: `status`
- Sort Key: `expire_date`

## Project Structure

```
clouddrop/
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   │   ├── upload.py      # POST /upload/init, /upload/complete
│   │   │   ├── files.py       # GET/DELETE /files/{id}/*
│   │   │   ├── health.py      # GET /health
│   │   │   ├── stats.py       # GET /stats
│   │   │   └── router.py      # API router
│   │   ├── services/
│   │   │   ├── s3_service.py      # Pre-signed URL generation
│   │   │   ├── dynamo_service.py  # DynamoDB CRUD
│   │   │   └── file_service.py    # Business logic
│   │   ├── models/
│   │   │   ├── file.py        # FileModel
│   │   │   └── schemas.py     # Request/Response schemas
│   │   ├── utils/
│   │   │   ├── security.py    # Password hash, JWT, tokens
│   │   │   ├── shortcode.py   # Short code generation
│   │   │   └── validators.py  # Input validation
│   │   ├── config.py          # Settings (Pydantic)
│   │   └── main.py            # FastAPI app
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── UploadZone.tsx     # Drag & drop (single/multi)
│   │   │   ├── ProgressBar.tsx    # Upload progress
│   │   │   ├── ShareLink.tsx      # Share link + QR code
│   │   │   ├── FileInfo.tsx       # File details + preview
│   │   │   └── PasswordInput.tsx  # Password form
│   │   ├── pages/
│   │   │   ├── Home.tsx       # Upload page
│   │   │   ├── Download.tsx   # Download page
│   │   │   └── Stats.tsx      # Statistics page
│   │   ├── hooks/
│   │   │   ├── useUpload.ts       # Single file upload
│   │   │   ├── useMultiUpload.ts  # Multi file upload
│   │   │   └── useDownload.ts     # Download logic
│   │   ├── services/
│   │   │   └── api.ts         # Axios client
│   │   └── types/
│   │       └── index.ts       # TypeScript types
│   ├── package.json
│   └── Dockerfile
├── lambda/
│   └── cleanup/
│       ├── handler.py         # Cleanup expired files
│       └── requirements.txt
├── infrastructure/
│   └── cloudformation.yaml
├── docs/
│   └── OPERATIONS.md          # Deployment guide
└── docker-compose.yml
```

## Setup

### Prerequisites

- Python 3.11+
- Node.js 18+
- AWS CLI configured (or LocalStack)

### Local Development

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pytest                              # Run tests
uvicorn app.main:app --reload       # Start server :8000

# Frontend
cd frontend
npm install
npm run typecheck                   # Type check
npm run lint                        # Lint
npm run dev                         # Start dev server :5173
```

### Environment Variables

```bash
# .env
DEBUG=true
SECRET_KEY=your-secret-key

# AWS
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=ap-northeast-1
S3_BUCKET_NAME=clouddrop-files
DYNAMODB_TABLE_NAME=clouddrop-files

# LocalStack (development)
S3_ENDPOINT_URL=http://localhost:4566
DYNAMODB_ENDPOINT_URL=http://localhost:4566

# Limits
MAX_FILE_SIZE=104857600             # 100MB
UPLOAD_URL_EXPIRY=900               # 15 min
DOWNLOAD_URL_EXPIRY=3600            # 1 hour
DEFAULT_EXPIRY_DAYS=7

# Frontend
FRONTEND_URL=http://localhost:5173
CORS_ORIGINS=["http://localhost:5173"]
```

### Production Deployment

See `docs/OPERATIONS.md` for:
- AWS resource creation (S3, DynamoDB, IAM, EC2)
- Docker deployment
- Lambda deployment
- CI/CD setup

## Security

| Layer | Implementation |
|-------|---------------|
| Upload | Pre-signed URLs (15 min expiry), file type validation, size limit |
| Storage | S3 server-side encryption, no public access |
| Access | Pre-signed download URLs (1 hour expiry), password protection (bcrypt) |
| Auth | JWT access tokens for password-protected files |
| Rate Limit | 20 req/min (upload init), 30 req/min (upload complete) |
| Short Codes | 8 characters, ~10^14 combinations |
| Deletion | Requires delete token issued at upload |

## Constraints

| Limit | Value |
|-------|-------|
| Max file size | 100 MB |
| Max files per upload | 10 |
| Expiry range | 1-30 days |
| Short code length | 8 characters |
| Upload URL expiry | 15 minutes |
| Download URL expiry | 1 hour |

## License

MIT
