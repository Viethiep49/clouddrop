from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Application
    app_name: str = "CloudDrop"
    app_version: str = "1.0.0"
    debug: bool = False

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # AWS Configuration
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "ap-northeast-1"

    # S3 Configuration
    s3_bucket_name: str = "clouddrop-files"
    s3_endpoint_url: str | None = None  # For LocalStack

    # DynamoDB Configuration
    dynamodb_table_name: str = "clouddrop-files"
    dynamodb_endpoint_url: str | None = None  # For LocalStack

    # Upload Configuration
    max_file_size: int = 100 * 1024 * 1024  # 100MB
    max_storage_per_session: int = 500 * 1024 * 1024  # 500MB
    upload_url_expiry: int = 900  # 15 minutes
    download_url_expiry: int = 3600  # 1 hour

    # File Configuration
    default_expiry_days: int = 7
    min_expiry_days: int = 1
    max_expiry_days: int = 30
    short_code_length: int = 8

    # Security
    secret_key: str = "your-secret-key-change-in-production"
    delete_token_length: int = 32

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Frontend URL (for share links)
    frontend_url: str = "http://localhost:5173"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
