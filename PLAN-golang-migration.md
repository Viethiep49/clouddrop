# 🐹 CloudDrop Go Migration — Mentor Roadmap

> **Mode**: Mentor — Bạn tự code, tôi hướng dẫn & review từng bước.
> **Stack**: Go 1.22+ · `net/http` · `pgx` · `aws-sdk-go-v2` · Clean Architecture
> **Target folder**: `backend-go/` (song song với `backend/` Python)

---

## 📌 Architecture Decision

Python backend dùng **DynamoDB** (NoSQL). Go backend sẽ dùng **PostgreSQL** (SQL thuần với `pgx`) vì:
- Rèn luyện SQL thật sự (chuẩn HENNGE interview)
- GORM bị cấm → phải viết SQL tay → cần relational DB
- DynamoDB SDK cho Go rất verbose, không phù hợp mục tiêu học

**API Contract giữ nguyên 100%** — Frontend không cần chỉnh.

---

## 🗂 File Structure Mục Tiêu

```text
backend-go/
├── cmd/
│   └── api/
│       └── main.go              # Entry: wire all layers, start server
├── internal/
│   ├── config/
│   │   └── config.go            # Load .env → Config struct
│   ├── domain/
│   │   ├── file.go              # File struct, FileStatus enum, errors
│   │   └── repository.go        # FileRepository interface
│   ├── postgres/
│   │   ├── db.go                # pgx pool init
│   │   └── file_repo.go         # Implement FileRepository with SQL
│   ├── usecase/
│   │   ├── file_usecase.go      # Implement FileUsecase interface
│   │   └── file_usecase_test.go # Table-Driven Tests (mock repo)
│   ├── delivery/
│   │   └── http/
│   │       ├── router.go        # net/http ServeMux setup
│   │       ├── file_handler.go  # GET /files/:id, DELETE /files/:id
│   │       ├── upload_handler.go # POST /upload/init, POST /upload/complete
│   │       ├── share_handler.go # GET /s/:short_code
│   │       └── health_handler.go
│   ├── middleware/
│   │   ├── cors.go
│   │   ├── logger.go
│   │   └── ratelimit.go
│   └── aws/
│       └── s3.go                # S3 presigned URL service
├── pkg/
│   └── utils/
│       ├── id.go                # generate_file_id, short_code
│       ├── crypto.go            # hash_password, verify_password, tokens
│       └── respond.go           # JSON helper: WriteJSON, WriteError
├── migrations/
│   └── 001_create_files.sql     # PostgreSQL schema
├── Makefile
├── Dockerfile
└── go.mod
```

---

## 🗄 PostgreSQL Schema (Thay DynamoDB)

```sql
-- migrations/001_create_files.sql
CREATE TYPE file_status AS ENUM ('pending', 'active', 'expired', 'deleted');

CREATE TABLE files (
    file_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    original_name TEXT        NOT NULL,
    size_bytes    BIGINT      NOT NULL,
    mime_type     TEXT        NOT NULL,
    s3_key        TEXT        NOT NULL UNIQUE,
    upload_date   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expire_date   TIMESTAMPTZ NOT NULL,
    status        file_status NOT NULL DEFAULT 'pending',
    download_count INT        NOT NULL DEFAULT 0,
    password_hash TEXT,
    uploader_ip_hash TEXT,
    short_code    TEXT        NOT NULL UNIQUE,
    delete_token  TEXT
);

CREATE INDEX idx_files_short_code ON files(short_code);
CREATE INDEX idx_files_status ON files(status);
CREATE INDEX idx_files_expire ON files(expire_date);
```

---

## 🔗 API Contract (Giữ Nguyên 100%)

| Method | Path | Python Handler | Go Handler |
|--------|------|----------------|------------|
| POST | `/api/v1/upload/init` | `upload.py` | `upload_handler.go` |
| POST | `/api/v1/upload/complete` | `upload.py` | `upload_handler.go` |
| GET | `/api/v1/files/{file_id}` | `files.py` | `file_handler.go` |
| GET | `/api/v1/files/{file_id}/download` | `files.py` | `file_handler.go` |
| GET | `/api/v1/files/{file_id}/preview` | `files.py` | `file_handler.go` |
| POST | `/api/v1/files/{file_id}/verify` | `files.py` | `file_handler.go` |
| DELETE | `/api/v1/files/{file_id}` | `files.py` | `file_handler.go` |
| GET | `/api/v1/files/{file_id}/qrcode` | `files.py` | `file_handler.go` |
| GET | `/s/{short_code}` | `files.py` | `share_handler.go` |
| GET | `/api/v1/health` | `health.py` | `health_handler.go` |
| GET | `/api/v1/stats` | `stats.py` | `file_handler.go` |

---

## 🚀 Lộ Trình 5 Phase

---

### ✅ PHASE 1 — Foundation
**Mục tiêu**: Project khởi động được, đọc config, kết nối DB.

#### Bước 1: Init Project
```bash
mkdir backend-go && cd backend-go
go mod init github.com/Viethiep49/clouddrop/backend-go
```

**Tự làm:**
- Tạo `cmd/api/main.go` — in `"CloudDrop Go server starting..."`
- Tạo `go.mod` đúng module path

**Thư viện cần cài:**
```bash
go get github.com/jackc/pgx/v5
go get github.com/aws/aws-sdk-go-v2
go get github.com/aws/aws-sdk-go-v2/config
go get github.com/aws/aws-sdk-go-v2/service/s3
go get github.com/aws/aws-sdk-go-v2/service/s3/s3manager
go get github.com/golang-jwt/jwt/v5
go get golang.org/x/crypto
```

**Khi hỏi tôi:** `"Bước 1: Cần viết go.mod và main.go cơ bản như thế nào?"`

---

#### Bước 2: Config Layer (`internal/config/config.go`)
**Map từ Python `config.py` sang Go:**

| Python field | Go field | Type |
|---|---|---|
| `aws_access_key_id` | `AWSAccessKeyID` | `string` |
| `aws_secret_access_key` | `AWSSecretAccessKey` | `string` |
| `aws_region` | `AWSRegion` | `string` |
| `s3_bucket_name` | `S3BucketName` | `string` |
| `s3_endpoint_url` | `S3EndpointURL` | `string` |
| `dynamodb_table_name` | ~~N/A~~ | ~~N/A~~ |
| `database_url` | `DatabaseURL` | `string` ← **NEW** |
| `max_file_size` | `MaxFileSize` | `int64` |
| `upload_url_expiry` | `UploadURLExpiry` | `int` |
| `download_url_expiry` | `DownloadURLExpiry` | `int` |
| `default_expiry_days` | `DefaultExpiryDays` | `int` |
| `short_code_length` | `ShortCodeLength` | `int` |
| `secret_key` | `SecretKey` | `string` |
| `delete_token_length` | `DeleteTokenLength` | `int` |
| `cors_origins` | `CORSOrigins` | `[]string` |
| `frontend_url` | `FrontendURL` | `string` |
| `port` | `Port` | `string` |

**Tự làm:** Dùng `os.Getenv()` thuần, KHÔNG cần thư viện.

**Khi hỏi tôi:** `"Bước 2: Cách parse []string từ env var và cung cấp default value trong Go?"`

---

#### Bước 3: Database Connection (`internal/postgres/db.go`)
**Mục tiêu**: Mở pgx connection pool, expose hàm `Ping()` để test.

**Tự làm:**
```go
// Gợi ý function signature
func NewPool(ctx context.Context, connString string) (*pgxpool.Pool, error)
```

**Khi hỏi tôi:** `"Bước 3: pgxpool.New vs pgx.Connect khác nhau thế nào? Dùng cái nào?"`

---

### ✅ PHASE 2 — Domain & Repository (TDD)
**Mục tiêu**: Định nghĩa core structs và SQL queries. Phải pass tests.

#### Bước 4: Domain Layer (`internal/domain/`)

**File `file.go` — Map từ Python `FileModel`:**
```go
type FileStatus string

const (
    StatusPending FileStatus = "pending"
    StatusActive  FileStatus = "active"
    StatusExpired FileStatus = "expired"
    StatusDeleted FileStatus = "deleted"
)

type File struct {
    FileID         string
    OriginalName   string
    SizeBytes      int64
    MimeType       string
    S3Key          string
    UploadDate     time.Time
    ExpireDate     time.Time
    Status         FileStatus
    DownloadCount  int
    PasswordHash   *string   // nullable
    UploaderIPHash *string   // nullable
    ShortCode      string
    DeleteToken    *string   // nullable
}
```

**File `repository.go` — Interface:**
```go
type FileRepository interface {
    Create(ctx context.Context, file *File) error
    GetByID(ctx context.Context, fileID string) (*File, error)
    GetByShortCode(ctx context.Context, shortCode string) (*File, error)
    UpdateStatus(ctx context.Context, fileID string, status FileStatus) error
    UpdateDeleteToken(ctx context.Context, fileID string, token string) error
    IncrementDownload(ctx context.Context, fileID string) error
    GetStats(ctx context.Context) (*StatsData, error)
}
```

**Tự làm:** Tạo 2 files trên.

**Khi hỏi tôi:** `"Bước 4: *string vs sql.NullString trong Go, dùng cái nào khi dùng pgx?"`

---

#### Bước 5: Repository Implementation + Tests (`internal/postgres/file_repo.go`)

**Mục tiêu**: Implement `FileRepository` interface với raw SQL + `pgx`.

**SQL cần viết:**
```sql
-- GetByID
SELECT file_id, original_name, size_bytes, mime_type, s3_key,
       upload_date, expire_date, status, download_count,
       password_hash, uploader_ip_hash, short_code, delete_token
FROM files WHERE file_id = $1

-- Create
INSERT INTO files (file_id, original_name, size_bytes, mime_type, s3_key,
                   upload_date, expire_date, status, password_hash,
                   uploader_ip_hash, short_code)
VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)
```

**Test với Testcontainers hoặc mock interface:**
```go
// Table-Driven Test pattern
func TestGetByID(t *testing.T) {
    tests := []struct {
        name    string
        fileID  string
        want    *domain.File
        wantErr bool
    }{
        {name: "found", ...},
        {name: "not found", wantErr: true},
    }
    for _, tt := range tests { ... }
}
```

**Khi hỏi tôi:** `"Bước 5: Dùng pgx.Rows.Scan với nullable field (*string) thế nào?"`

---

### ✅ PHASE 3 — Usecase & AWS
**Mục tiêu**: Business logic + S3 integration.

#### Bước 6: AWS S3 Service (`internal/aws/s3.go`)

**Map từ Python `s3_service.py`:**

| Python method | Go method |
|---|---|
| `generate_upload_url()` | `GeneratePresignedUpload(ctx, fileID, filename, mimeType)` |
| `generate_download_url()` | `GeneratePresignedDownload(ctx, s3Key, filename)` |
| `generate_preview_url()` | `GeneratePresignedPreview(ctx, s3Key, mimeType)` |
| `file_exists()` | `FileExists(ctx, s3Key)` |
| `delete_file()` | `DeleteObject(ctx, s3Key)` |

**Khi hỏi tôi:** `"Bước 6: Cách tạo presigned POST URL với aws-sdk-go-v2 cho S3?"`

---

#### Bước 7: Usecase Layer + Tests (`internal/usecase/file_usecase.go`)

**Map từ Python `FileService`:**

| Python method | Go method |
|---|---|
| `init_upload()` | `InitUpload(ctx, req InitUploadRequest)` |
| `complete_upload()` | `CompleteUpload(ctx, fileID string)` |
| `get_file_info()` | `GetFileInfo(ctx, fileID string)` |
| `get_download_url()` | `GetDownloadURL(ctx, fileID, password, token string)` |
| `get_preview_url()` | `GetPreviewURL(ctx, fileID, password, token string)` |
| `verify_password()` | `VerifyPassword(ctx, fileID, password string)` |
| `delete_file()` | `DeleteFile(ctx, fileID, deleteToken string)` |

**Test pattern (dùng mock):**
```go
// Tạo MockFileRepository implement interface
// Test InitUpload khi DB lỗi → expect error
// Test InitUpload happy path → expect UploadInitData
```

**Khi hỏi tôi:** `"Bước 7: Dùng testify/mock hay tự viết mock struct cho interface?"`

---

### ✅ PHASE 4 — HTTP Delivery

#### Bước 8: Utils Package (`pkg/utils/`)

**Map từ Python `app/utils/`:**
```go
// id.go
func GenerateFileID() string           // UUID v4
func GenerateShortCode(length int) string // random alphanumeric

// crypto.go
func HashPassword(password string) (string, error)  // bcrypt
func VerifyPassword(hash, password string) bool
func HashIP(ip string) string                       // SHA256
func GenerateDeleteToken(length int) string         // crypto/rand
func CreateAccessToken(fileID, secret string) (string, error) // JWT
func VerifyAccessToken(token, fileID, secret string) bool

// respond.go
func WriteJSON(w http.ResponseWriter, status int, data any)
func WriteError(w http.ResponseWriter, status int, code, message string)
```

**Khi hỏi tôi:** `"Bước 8: JWT payload cần chứa gì để verify fileID?"`

---

#### Bước 9: HTTP Handlers + Router (`internal/delivery/http/`)

**Router dùng Go 1.22 routing:**
```go
mux := http.NewServeMux()
// Go 1.22 syntax: METHOD /path/{param}
mux.HandleFunc("GET /api/v1/files/{fileID}", h.GetFileInfo)
mux.HandleFunc("GET /api/v1/files/{fileID}/download", h.GetDownloadURL)
mux.HandleFunc("POST /api/v1/files/{fileID}/verify", h.VerifyPassword)
mux.HandleFunc("DELETE /api/v1/files/{fileID}", h.DeleteFile)
mux.HandleFunc("POST /api/v1/upload/init", h.InitUpload)
mux.HandleFunc("POST /api/v1/upload/complete", h.CompleteUpload)
mux.HandleFunc("GET /s/{shortCode}", h.RedirectShortCode)
mux.HandleFunc("GET /api/v1/health", h.Health)
```

**Handler pattern:**
```go
func (h *FileHandler) GetFileInfo(w http.ResponseWriter, r *http.Request) {
    fileID := r.PathValue("fileID") // Go 1.22
    data, err := h.usecase.GetFileInfo(r.Context(), fileID)
    if err != nil {
        // Map domain errors → HTTP status
        return
    }
    utils.WriteJSON(w, http.StatusOK, Response{Success: true, Data: data})
}
```

**Khi hỏi tôi:** `"Bước 9: Cách đọc Header X-File-Password và X-Delete-Token trong Go?"`

---

#### Bước 10: Middleware (`internal/middleware/`)

**CORS middleware:**
```go
// Tự implement, không dùng thư viện
func CORS(origins []string) func(http.Handler) http.Handler
```

**Logger middleware:**
```go
func Logger(next http.Handler) http.Handler
// Log: method, path, status, duration
```

**Rate limiter:**
```go
// Dùng sync.Map + time.Ticker để track per-IP
// Hoặc đơn giản hơn: in-memory map với cleanup goroutine
```

**Khi hỏi tôi:** `"Bước 10: Middleware chain trong net/http hoạt động thế nào?"`

---

### ✅ PHASE 5 — Wiring & Docker

#### Bước 11: Wire Everything (`cmd/api/main.go`)
```go
func main() {
    cfg := config.Load()
    
    pool, _ := postgres.NewPool(ctx, cfg.DatabaseURL)
    defer pool.Close()
    
    s3Svc := aws.NewS3Service(cfg)
    
    fileRepo := postgres.NewFileRepository(pool)
    fileUC  := usecase.NewFileUsecase(fileRepo, s3Svc, cfg)
    
    fileHandler   := http.NewFileHandler(fileUC)
    uploadHandler := http.NewUploadHandler(fileUC)
    
    router := http.NewRouter(fileHandler, uploadHandler)
    
    srv := &http.Server{
        Addr:    ":" + cfg.Port,
        Handler: middleware.Chain(router, middleware.CORS, middleware.Logger),
    }
    srv.ListenAndServe()
}
```

#### Bước 12: Dockerfile (Multi-stage)
```dockerfile
FROM golang:1.22-alpine AS builder
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 GOOS=linux go build -o server ./cmd/api

FROM alpine:latest
WORKDIR /app
COPY --from=builder /app/server .
EXPOSE 8000
CMD ["./server"]
```

---

## 📋 Checklist Tổng

| Phase | Bước | Status | Mục tiêu |
|-------|------|--------|-----------|
| 1 | 1 | ⬜ | `go mod init`, `main.go` cơ bản |
| 1 | 2 | ⬜ | `config.go` đọc env vars |
| 1 | 3 | ⬜ | `postgres/db.go` kết nối pgx pool |
| 2 | 4 | ⬜ | `domain/file.go` + `domain/repository.go` |
| 2 | 5 | ⬜ | `postgres/file_repo.go` + Table-Driven Tests |
| 3 | 6 | ⬜ | `aws/s3.go` presigned URLs |
| 3 | 7 | ⬜ | `usecase/file_usecase.go` + mock tests |
| 4 | 8 | ⬜ | `pkg/utils/` (id, crypto, respond) |
| 4 | 9 | ⬜ | HTTP handlers + router |
| 4 | 10 | ⬜ | CORS, Logger, Rate-limit middleware |
| 5 | 11 | ⬜ | `main.go` wiring hoàn chỉnh |
| 5 | 12 | ⬜ | Dockerfile multi-stage |

---

## 💬 Cách dùng plan này (Mentor Mode)

Khi muốn làm bước nào, nhắn:
```
"Bắt đầu Bước 3: Hướng dẫn tôi tạo pgx connection pool"
"Review code Bước 5 của tôi, đây là file_repo.go: [paste code]"
"Tôi bị lỗi ở Bước 9: [error message]"
"Bước 7 xong rồi, chuyển sang Bước 8 đi"
```
