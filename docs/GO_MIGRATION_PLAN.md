# Kế Hoạch Chuyển Đổi CloudDrop sang Go (Detailed Migration Plan)

Tài liệu này hướng dẫn chi tiết từng bước để bạn tự thực hiện việc viết lại backend của dự án CloudDrop từ Python (FastAPI) sang Go.

## Mục Tiêu
Thay thế toàn bộ backend Python và Lambda functions bằng Go để tối ưu hiệu suất, an toàn về kiểu dữ liệu (type safety) và dễ dàng triển khai (single binary). Giữ nguyên API contract để Frontend React không cần sửa đổi nhiều.

## 1. Chuẩn Bị & Cấu Trúc Dự Án (Setup)

### 1.1. Khởi tạo Module
Trong thư mục gốc, đổi tên thư mục `backend` cũ (ví dụ thành `backend_python`) và tạo `backend` mới.

```bash
mv backend backend_legacy
mkdir backend
cd backend
go mod init github.com/Viethiep49/clouddrop
```

### 1.2. Cấu Trúc Thư Mục Chuẩn (Standard Layout)
Tạo theo cấu trúc sau:

```text
backend/
├── cmd/
│   └── server/
│       └── main.go       # Điểm entry chạy server
├── internal/
│   ├── config/           # Load biến môi trường
│   ├── models/           # Định nghĩa Struct mapping với DB
│   ├── handlers/         # Xử lý HTTP Request (Controller)
│   ├── middleware/       # Auth, Logging
│   ├── repository/       # Tương tác Database (GORM)
│   └── services/         # Logic nghiệp vụ (S3, Logic phức tạp)
└── pkg/
    └── utils/            # Hàm tiện ích chung
```

### 1.3. Cài Đặt Thư Viện Cần Thiết
Chạy lệnh sau để cài các gói phổ biến:

```bash
# Web Framework
go get -u github.com/gin-gonic/gin

# Database (ORM & Driver)
go get -u gorm.io/gorm
go get -u gorm.io/driver/postgres

# Config Management
go get -u github.com/spf13/viper

# AWS SDK v2
go get -u github.com/aws/aws-sdk-go-v2
go get -u github.com/aws/aws-sdk-go-v2/config
go get -u github.com/aws/aws-sdk-go-v2/service/s3

# Authentication (JWT)
go get -u github.com/golang-jwt/jwt/v5
```

---

## 2. Triển Khai Database & Models (Lớp Dữ Liệu)

### 2.1. Định nghĩa Models (`internal/models/`)
Chuyển đổi các class Pydantic/SQLAlchemy sang Go Struct. Ví dụ với `File`:

```go
// internal/models/file.go
package models

import (
    "time"
    "gorm.io/gorm"
)

type File struct {
    ID        string         `gorm:"primaryKey;type:uuid;default:gen_random_uuid()"`
    Filename  string         `gorm:"not null"`
    Size      int64          `gorm:"not null"`
    MimeType  string
    S3Key     string         `gorm:"uniqueIndex"`
    OwnerID   string         `gorm:"index"` // Nếu có Auth
    CreatedAt time.Time
    UpdatedAt time.Time
    DeletedAt gorm.DeletedAt `gorm:"index"`
}
```

### 2.2. Kết nối Database (`internal/repository/`)
Thiết lập connection pool với GORM.

```go
// internal/repository/db.go
package repository

import (
    "gorm.io/driver/postgres"
    "gorm.io/gorm"
)

func NewDatabase(dsn string) (*gorm.DB, error) {
    db, err := gorm.Open(postgres.Open(dsn), &gorm.Config{})
    if err != nil {
        return nil, err
    }
    return db, nil
}
```

---

## 3. Các Service Cốt Lõi (Core Services)

### 3.1. AWS S3 Service (`internal/services/`)
Viết logic tạo Presigned URL để upload file (Frontend sẽ upload trực tiếp lên S3).

*   Sử dụng `service/s3` của AWS SDK v2.
*   Cần implement method: `GeneratePresignedUploadURL(key string) (string, error)`

### 3.2. Authentication (`internal/middleware/`)
*   Viết middleware chặn request, verify JWT token từ header `Authorization`.
*   Parse claims để lấy `user_id` và gán vào context của Gin (`c.Set("userID", uid)`).

---

## 4. Hiện Thực Hóa API (Handlers)

Dùng **Gin** để định nghĩa route.

### 4.1. File Handlers (`internal/handlers/file.go`)
*   `POST /api/v1/files/upload`: Gọi S3 Service lấy Presigned URL, lưu metadata sơ bộ vào DB (status: 'pending').
*   `GET /api/v1/files`: Query DB lấy danh sách file (có phân trang).
*   `DELETE /api/v1/files/:id`: Soft delete trong DB, gọi S3 Service xóa object (hoặc để Lambda cleanup sau).

### 4.2. Setup Router (`cmd/server/main.go`)

```go
func main() {
    // Load config...
    // Connect DB...

    r := gin.Default()
    
    // Setup CORS
    r.Use(cors.New(cors.Config{
        AllowOrigins: []string{"http://localhost:5173"},
        // ...
    }))

    v1 := r.Group("/api/v1")
    {
        files := v1.Group("/files")
        files.Use(AuthMiddleware()) // Bảo vệ endpoint
        {
            files.POST("/upload", fileHandler.Upload)
            files.GET("", fileHandler.List)
        }
    }

    r.Run(":8000")
}
```

---

## 5. AWS Lambda (Background Tasks)

Go rất mạnh cho Lambda vì khởi động nhanh (low cold start).

### 5.1. Thumbnail Generator
*   Tạo thư mục `lambda/thumbnail`.
*   Dùng thư viện `github.com/disintegration/imaging` để resize ảnh.
*   Logic:
    1.  Lắng nghe S3 Event (ObjectCreated).
    2.  Download ảnh gốc về `/tmp`.
    3.  Resize.
    4.  Upload ảnh thumb lên S3.

### 5.2. Build & Deploy Lambda
Khác với Python, bạn phải build ra binary.
```bash
GOOS=linux GOARCH=arm64 go build -o bootstrap main.go
zip function.zip bootstrap
```

---

## 6. Docker & Chạy Local

Cập nhật `Dockerfile` cho Backend để dùng Multi-stage build (tối ưu dung lượng image).

```dockerfile
# Build Stage
FROM golang:1.21-alpine AS builder
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN go build -o main ./cmd/server

# Run Stage
FROM alpine:latest
WORKDIR /app
COPY --from=builder /app/main .
CMD ["./main"]
```

## Checklist Kiểm Tra

- [ ] Kết nối thành công đến PostgreSQL Docker hiện tại.
- [ ] API trả về JSON đúng format cũ của Python ( snake_case vs camelCase).
- [ ] Upload file từ Frontend hoạt động (Presigned URL đúng).
- [ ] Login/Logout hoạt động.
