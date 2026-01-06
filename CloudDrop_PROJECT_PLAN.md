# CloudDrop - Project Plan

> File Sharing Service on AWS
> Author: Hiepp
> Purpose: Portfolio project for HENNGE Global Internship

---

## Overview

WeTransfer/Google Drive lite: Upload files, get shareable links, auto-expire.

**Goals:**
- AWS skills: S3, DynamoDB, Lambda, EC2, CloudFront
- Full-stack: FastAPI + React + TypeScript
- DevOps: Docker, CI/CD, IaC
- 100% AWS Free Tier

---

## Features

| Feature | Status |
|---------|--------|
| Pre-signed URL upload | Done |
| Shareable short links | Done |
| Password protection (bcrypt) | Done |
| Auto-expiry (1-30 days) | Done |
| File preview (image/PDF/video/audio) | Done |
| QR code generation | Done |
| Multiple file upload | Done |
| Download counter | Done |
| Stats dashboard | Done |
| Rate limiting | Done |
| Lambda cleanup | Code done |

**Constraints:** Max 100MB, expiry 1-30 days, short code 8 chars

---

## Tech Stack

| Layer | Stack |
|-------|-------|
| Backend | Python 3.11, FastAPI, Boto3, Pydantic, Passlib, python-jose, slowapi |
| Frontend | React 18, TypeScript 5, Vite, TailwindCSS, Axios, react-dropzone |
| Database | DynamoDB (file_id PK, shortcode-index GSI, expire-index GSI) |
| Storage | S3 (pre-signed URLs) |
| Serverless | Lambda + EventBridge (daily cleanup) |
| Infra | Docker, CloudFormation, GitHub Actions |

---

## Implementation Status

| Phase | Description | Status |
|-------|-------------|--------|
| 1 | Backend foundation (config, models, utils) | Done |
| 2 | Upload API (S3 service, DynamoDB service) | Done |
| 3 | Download API (files, preview, QR) | Done |
| 4 | Frontend (components, pages, hooks) | Done |
| 5 | Enhanced (password, multi-upload, stats) | Done |
| 6 | Documentation (README, OPERATIONS) | Done |
| 7 | AWS deployment | Pending |

---

## Quick Start

### 1. Test Local

```bash
# Backend
cd backend && python -m venv venv && source venv/bin/activate
pip install -r requirements.txt && pytest

# Frontend
cd frontend && npm install && npm run typecheck && npm run lint
```

### 2. Run Local

```bash
# Backend (Terminal 1)
cd backend && uvicorn app.main:app --reload

# Frontend (Terminal 2)
cd frontend && npm run dev
```

Test: http://localhost:5173

### 3. Deploy AWS

See `docs/OPERATIONS.md`:
1. S3 bucket + CORS
2. DynamoDB table + GSIs
3. IAM roles
4. EC2 + Docker
5. Lambda + EventBridge

---

## API Summary

| Endpoint | Method | Description |
|----------|--------|-------------|
| /upload/init | POST | Get pre-signed S3 URL |
| /upload/complete | POST | Confirm, get share link |
| /files/{id} | GET | File metadata |
| /files/{id}/download | GET | Download URL |
| /files/{id}/preview | GET | Preview URL |
| /files/{id}/verify | POST | Verify password |
| /files/{id}/qrcode | GET | QR code image |
| /files/{id} | DELETE | Delete (requires token) |
| /s/{code} | GET | Redirect to download |
| /health | GET | Health check |
| /stats | GET | Statistics |

---

## Security

| Risk | Mitigation |
|------|------------|
| Large files | 100MB limit, validation |
| Malicious files | Type/extension blocking |
| Unauthorized access | Pre-signed URLs (expiry) |
| Password brute force | bcrypt, rate limiting |
| Link guessing | 8-char random codes |
| Unauthorized delete | Delete token required |

---

## Interview Points

**Q: Why pre-signed URLs?**
> Direct S3 upload bypasses server, t2.micro can handle high concurrency, S3 scales automatically.

**Q: Why DynamoDB over RDS?**
> Serverless, pay-per-request, schema flexible, built-in TTL, GSI for queries.

**Q: How to scale?**
> S3/DynamoDB auto-scale. Add ALB + ASG for EC2. CloudFront for CDN. SQS for async.

**Q: Security for shared files?**
> Pre-signed URLs expire, 8-char random codes, optional bcrypt password, rate limiting.

---

## Files

```
backend/app/
  api/v1/         upload.py, files.py, health.py, stats.py
  services/       s3_service.py, dynamo_service.py, file_service.py
  models/         file.py, schemas.py
  utils/          security.py, shortcode.py, validators.py
  config.py, main.py

frontend/src/
  components/     UploadZone, ProgressBar, ShareLink, FileInfo, PasswordInput
  pages/          Home, Download, Stats, NotFound
  hooks/          useUpload, useMultiUpload, useDownload
  services/       api.ts
  types/          index.ts

lambda/cleanup/   handler.py
docs/             OPERATIONS.md
```

---

*Last updated: December 2024*
