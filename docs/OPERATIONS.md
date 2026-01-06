# Operations Setup Guide

## Table of Contents

1. [Local Development with Docker](#1-local-development-with-docker)
2. [AWS Infrastructure Setup](#2-aws-infrastructure-setup)
3. [CI/CD with GitHub Actions](#3-cicd-with-github-actions)
4. [Production Deployment](#4-production-deployment)
5. [Lambda Deployment](#5-lambda-deployment)
6. [Monitoring](#6-monitoring)

---

## 1. Local Development with Docker

### 1.1 Prerequisites

- Docker Desktop installed
- Docker Compose v2+

### 1.2 Start LocalStack (Mock AWS)

```bash
docker-compose up -d
```

This starts:
- LocalStack (S3, DynamoDB) on port 4566
- Backend on port 8000
- Frontend on port 5173

### 1.3 Create Local AWS Resources

```bash
# Create S3 bucket
aws --endpoint-url=http://localhost:4566 s3 mb s3://clouddrop-files

# Create DynamoDB table
aws --endpoint-url=http://localhost:4566 dynamodb create-table \
  --table-name clouddrop-files \
  --attribute-definitions \
    AttributeName=file_id,AttributeType=S \
    AttributeName=short_code,AttributeType=S \
    AttributeName=status,AttributeType=S \
    AttributeName=expire_date,AttributeType=S \
  --key-schema AttributeName=file_id,KeyType=HASH \
  --global-secondary-indexes \
    '[{"IndexName":"shortcode-index","KeySchema":[{"AttributeName":"short_code","KeyType":"HASH"}],"Projection":{"ProjectionType":"ALL"}},{"IndexName":"expire-index","KeySchema":[{"AttributeName":"status","KeyType":"HASH"},{"AttributeName":"expire_date","KeyType":"RANGE"}],"Projection":{"ProjectionType":"ALL"}}]' \
  --billing-mode PAY_PER_REQUEST
```

### 1.4 Environment Variables

Copy and edit `.env`:

```bash
cp .env.example .env
```

For local development:
```
S3_ENDPOINT_URL=http://localhost:4566
DYNAMODB_ENDPOINT_URL=http://localhost:4566
AWS_ACCESS_KEY_ID=test
AWS_SECRET_ACCESS_KEY=test
```

---

## 2. AWS Infrastructure Setup

### 2.1 Prerequisites

- AWS CLI configured
- IAM user with admin permissions

### 2.2 Create S3 Bucket

```bash
aws s3 mb s3://clouddrop-files-prod --region ap-northeast-1

# Enable CORS
aws s3api put-bucket-cors --bucket clouddrop-files-prod --cors-configuration '{
  "CORSRules": [{
    "AllowedHeaders": ["*"],
    "AllowedMethods": ["GET", "PUT", "POST", "DELETE"],
    "AllowedOrigins": ["https://your-domain.com"],
    "ExposeHeaders": ["ETag"],
    "MaxAgeSeconds": 3600
  }]
}'

# Block public access (use pre-signed URLs only)
aws s3api put-public-access-block --bucket clouddrop-files-prod \
  --public-access-block-configuration \
  "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
```

### 2.3 Create DynamoDB Table

```bash
aws dynamodb create-table \
  --table-name clouddrop-files \
  --attribute-definitions \
    AttributeName=file_id,AttributeType=S \
    AttributeName=short_code,AttributeType=S \
    AttributeName=status,AttributeType=S \
    AttributeName=expire_date,AttributeType=S \
  --key-schema AttributeName=file_id,KeyType=HASH \
  --global-secondary-indexes \
    '[{"IndexName":"shortcode-index","KeySchema":[{"AttributeName":"short_code","KeyType":"HASH"}],"Projection":{"ProjectionType":"ALL"}},{"IndexName":"expire-index","KeySchema":[{"AttributeName":"status","KeyType":"HASH"},{"AttributeName":"expire_date","KeyType":"RANGE"}],"Projection":{"ProjectionType":"ALL"}}]' \
  --billing-mode PAY_PER_REQUEST \
  --region ap-northeast-1
```

### 2.4 Create IAM Role for EC2

Create policy `clouddrop-ec2-policy.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::clouddrop-files-prod",
        "arn:aws:s3:::clouddrop-files-prod/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:UpdateItem",
        "dynamodb:DeleteItem",
        "dynamodb:Query"
      ],
      "Resource": [
        "arn:aws:dynamodb:ap-northeast-1:*:table/clouddrop-files",
        "arn:aws:dynamodb:ap-northeast-1:*:table/clouddrop-files/index/*"
      ]
    }
  ]
}
```

```bash
# Create role
aws iam create-role --role-name clouddrop-ec2-role \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "ec2.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  }'

# Attach policy
aws iam put-role-policy --role-name clouddrop-ec2-role \
  --policy-name clouddrop-policy \
  --policy-document file://clouddrop-ec2-policy.json

# Create instance profile
aws iam create-instance-profile --instance-profile-name clouddrop-ec2-profile
aws iam add-role-to-instance-profile \
  --instance-profile-name clouddrop-ec2-profile \
  --role-name clouddrop-ec2-role
```

### 2.5 Launch EC2 Instance

```bash
# Create security group
aws ec2 create-security-group \
  --group-name clouddrop-sg \
  --description "CloudDrop security group"

# Allow HTTP, HTTPS, SSH
aws ec2 authorize-security-group-ingress --group-name clouddrop-sg \
  --protocol tcp --port 22 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --group-name clouddrop-sg \
  --protocol tcp --port 80 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --group-name clouddrop-sg \
  --protocol tcp --port 443 --cidr 0.0.0.0/0

# Launch instance
aws ec2 run-instances \
  --image-id ami-0d52744d6551d851e \
  --instance-type t2.micro \
  --key-name your-key-pair \
  --security-groups clouddrop-sg \
  --iam-instance-profile Name=clouddrop-ec2-profile \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=clouddrop}]'
```

### 2.6 CloudFormation (Alternative)

Deploy all resources with CloudFormation:

```bash
aws cloudformation create-stack \
  --stack-name clouddrop \
  --template-body file://infrastructure/cloudformation.yaml \
  --capabilities CAPABILITY_IAM \
  --parameters \
    ParameterKey=Environment,ParameterValue=prod \
    ParameterKey=KeyPairName,ParameterValue=your-key-pair
```

---

## 3. CI/CD with GitHub Actions

### 3.1 Repository Secrets

Add these secrets in GitHub repository settings:

| Secret | Description |
|--------|-------------|
| AWS_ACCESS_KEY_ID | IAM user access key |
| AWS_SECRET_ACCESS_KEY | IAM user secret key |
| AWS_REGION | ap-northeast-1 |
| EC2_HOST | EC2 public IP or domain |
| EC2_SSH_KEY | Private key for SSH |
| S3_BUCKET_FRONTEND | S3 bucket for frontend |

### 3.2 Workflow Files

Create workflows in `.github/workflows/`:

**backend-ci.yml** - Run on PR:
- Install dependencies
- Run linter (ruff)
- Run tests (pytest)

**frontend-ci.yml** - Run on PR:
- Install dependencies
- Run linter (eslint)
- Type check (tsc)
- Build

**deploy.yml** - Run on merge to main:
- Build Docker image
- Push to ECR
- Deploy to EC2 via SSH
- Deploy frontend to S3

### 3.3 Enable Workflows

```bash
# Push workflows to repo
git add .github/workflows/
git commit -m "Add CI/CD workflows"
git push
```

---

## 4. Production Deployment

### 4.1 EC2 Server Setup

SSH into EC2:

```bash
ssh -i your-key.pem ec2-user@your-ec2-ip
```

Install Docker:

```bash
sudo yum update -y
sudo yum install -y docker
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -aG docker ec2-user
```

### 4.2 Deploy Backend

```bash
# Clone repo
git clone https://github.com/your-username/clouddrop.git
cd clouddrop

# Create .env file
cp .env.example .env
nano .env  # Edit with production values

# Build and run
docker-compose -f docker-compose.prod.yml up -d
```

### 4.3 Deploy Frontend to S3

```bash
cd frontend
npm install
npm run build

# Sync to S3
aws s3 sync dist/ s3://clouddrop-frontend-bucket --delete

# Set bucket for static hosting
aws s3 website s3://clouddrop-frontend-bucket \
  --index-document index.html \
  --error-document index.html
```

### 4.4 Setup CloudFront (Optional)

```bash
aws cloudfront create-distribution \
  --origin-domain-name clouddrop-frontend-bucket.s3.amazonaws.com \
  --default-root-object index.html
```

### 4.5 Setup Nginx (on EC2)

```nginx
# /etc/nginx/conf.d/clouddrop.conf
server {
    listen 80;
    server_name api.your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

### 4.6 Setup SSL with Certbot

```bash
sudo yum install -y certbot python3-certbot-nginx
sudo certbot --nginx -d api.your-domain.com
```

---

## 5. Lambda Deployment

### 5.1 Create Lambda Role

```bash
aws iam create-role --role-name clouddrop-lambda-role \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "lambda.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  }'

# Attach policies
aws iam attach-role-policy --role-name clouddrop-lambda-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam put-role-policy --role-name clouddrop-lambda-role \
  --policy-name clouddrop-lambda-policy \
  --policy-document file://clouddrop-ec2-policy.json
```

### 5.2 Package and Deploy

```bash
cd lambda/cleanup
pip install -r requirements.txt -t .
zip -r cleanup.zip .

aws lambda create-function \
  --function-name clouddrop-cleanup \
  --runtime python3.11 \
  --role arn:aws:iam::YOUR_ACCOUNT:role/clouddrop-lambda-role \
  --handler handler.handler \
  --zip-file fileb://cleanup.zip \
  --environment Variables="{S3_BUCKET_NAME=clouddrop-files-prod,DYNAMODB_TABLE_NAME=clouddrop-files}"
```

### 5.3 Setup Schedule (EventBridge)

```bash
# Create rule (daily at 00:00 UTC)
aws events put-rule \
  --name clouddrop-cleanup-schedule \
  --schedule-expression "cron(0 0 * * ? *)"

# Add Lambda target
aws events put-targets \
  --rule clouddrop-cleanup-schedule \
  --targets "Id"="1","Arn"="arn:aws:lambda:ap-northeast-1:YOUR_ACCOUNT:function:clouddrop-cleanup"

# Grant permission
aws lambda add-permission \
  --function-name clouddrop-cleanup \
  --statement-id eventbridge-invoke \
  --action lambda:InvokeFunction \
  --principal events.amazonaws.com \
  --source-arn arn:aws:events:ap-northeast-1:YOUR_ACCOUNT:rule/clouddrop-cleanup-schedule
```

---

## 6. Monitoring

### 6.1 CloudWatch Logs

Backend logs are automatically sent to CloudWatch when running on EC2 with proper IAM role.

View logs:
```bash
aws logs tail /aws/ec2/clouddrop --follow
```

### 6.2 CloudWatch Alarms

```bash
# High error rate alarm
aws cloudwatch put-metric-alarm \
  --alarm-name clouddrop-errors \
  --metric-name 5XXError \
  --namespace AWS/ApiGateway \
  --statistic Sum \
  --period 300 \
  --threshold 10 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 1
```

### 6.3 Budget Alert

```bash
aws budgets create-budget \
  --account-id YOUR_ACCOUNT \
  --budget '{
    "BudgetName": "clouddrop-budget",
    "BudgetLimit": {"Amount": "1", "Unit": "USD"},
    "TimeUnit": "MONTHLY",
    "BudgetType": "COST"
  }' \
  --notifications-with-subscribers '[{
    "Notification": {
      "NotificationType": "ACTUAL",
      "ComparisonOperator": "GREATER_THAN",
      "Threshold": 80
    },
    "Subscribers": [{
      "SubscriptionType": "EMAIL",
      "Address": "your-email@example.com"
    }]
  }]'
```

---

## Checklist

- [ ] S3 bucket created with CORS
- [ ] DynamoDB table created with GSIs
- [ ] IAM roles created (EC2, Lambda)
- [ ] EC2 instance launched
- [ ] Docker installed on EC2
- [ ] Backend deployed
- [ ] Frontend deployed to S3
- [ ] SSL certificate configured
- [ ] Lambda deployed
- [ ] EventBridge schedule created
- [ ] CloudWatch alarms configured
- [ ] Budget alerts configured
- [ ] GitHub secrets configured
- [ ] CI/CD workflows enabled
