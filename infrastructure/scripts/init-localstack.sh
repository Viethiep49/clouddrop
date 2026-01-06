#!/bin/bash

# Initialize LocalStack with required AWS resources

echo "Initializing LocalStack resources..."

# Create S3 bucket
awslocal s3 mb s3://clouddrop-files

# Configure CORS for S3 bucket
awslocal s3api put-bucket-cors --bucket clouddrop-files --cors-configuration '{
  "CORSRules": [
    {
      "AllowedHeaders": ["*"],
      "AllowedMethods": ["GET", "PUT", "POST", "DELETE", "HEAD"],
      "AllowedOrigins": ["*"],
      "MaxAgeSeconds": 3600
    }
  ]
}'

# Create DynamoDB table
awslocal dynamodb create-table \
  --table-name clouddrop-files \
  --attribute-definitions \
    AttributeName=file_id,AttributeType=S \
    AttributeName=status,AttributeType=S \
    AttributeName=expire_date,AttributeType=S \
    AttributeName=short_code,AttributeType=S \
  --key-schema \
    AttributeName=file_id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --global-secondary-indexes \
    '[
      {
        "IndexName": "expire-index",
        "KeySchema": [
          {"AttributeName": "status", "KeyType": "HASH"},
          {"AttributeName": "expire_date", "KeyType": "RANGE"}
        ],
        "Projection": {"ProjectionType": "ALL"}
      },
      {
        "IndexName": "shortcode-index",
        "KeySchema": [
          {"AttributeName": "short_code", "KeyType": "HASH"}
        ],
        "Projection": {"ProjectionType": "ALL"}
      }
    ]'

echo "LocalStack initialization complete!"
echo "S3 Bucket: clouddrop-files"
echo "DynamoDB Table: clouddrop-files"
