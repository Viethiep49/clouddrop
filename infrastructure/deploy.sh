#!/bin/bash

# CloudDrop Deployment Script
# Usage: ./deploy.sh [environment] [action]
# Examples:
#   ./deploy.sh staging deploy
#   ./deploy.sh production deploy
#   ./deploy.sh staging destroy

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default values
ENVIRONMENT=${1:-staging}
ACTION=${2:-deploy}
STACK_NAME="clouddrop-${ENVIRONMENT}"
REGION=${AWS_REGION:-ap-northeast-1}

echo -e "${GREEN}CloudDrop Deployment${NC}"
echo "Environment: ${ENVIRONMENT}"
echo "Action: ${ACTION}"
echo "Stack: ${STACK_NAME}"
echo "Region: ${REGION}"
echo ""

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo -e "${RED}Error: AWS CLI is not installed${NC}"
    exit 1
fi

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}Error: AWS credentials not configured${NC}"
    exit 1
fi

case $ACTION in
    deploy)
        echo -e "${YELLOW}Deploying CloudFormation stack...${NC}"

        aws cloudformation deploy \
            --template-file cloudformation.yaml \
            --stack-name $STACK_NAME \
            --parameter-overrides Environment=$ENVIRONMENT \
            --capabilities CAPABILITY_NAMED_IAM \
            --region $REGION \
            --no-fail-on-empty-changeset

        echo -e "${GREEN}Stack deployed successfully!${NC}"

        # Get outputs
        echo ""
        echo -e "${YELLOW}Stack Outputs:${NC}"
        aws cloudformation describe-stacks \
            --stack-name $STACK_NAME \
            --region $REGION \
            --query 'Stacks[0].Outputs[*].[OutputKey,OutputValue]' \
            --output table
        ;;

    destroy)
        echo -e "${RED}WARNING: This will delete all resources in stack ${STACK_NAME}${NC}"
        read -p "Are you sure? (y/N) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            echo -e "${YELLOW}Deleting stack...${NC}"

            # Empty S3 buckets first (required before deletion)
            FRONTEND_BUCKET=$(aws cloudformation describe-stacks \
                --stack-name $STACK_NAME \
                --region $REGION \
                --query 'Stacks[0].Outputs[?OutputKey==`FrontendBucketName`].OutputValue' \
                --output text 2>/dev/null || true)

            FILES_BUCKET=$(aws cloudformation describe-stacks \
                --stack-name $STACK_NAME \
                --region $REGION \
                --query 'Stacks[0].Outputs[?OutputKey==`FilesBucketName`].OutputValue' \
                --output text 2>/dev/null || true)

            if [ -n "$FRONTEND_BUCKET" ]; then
                echo "Emptying frontend bucket..."
                aws s3 rm s3://$FRONTEND_BUCKET --recursive || true
            fi

            if [ -n "$FILES_BUCKET" ]; then
                echo "Emptying files bucket..."
                aws s3 rm s3://$FILES_BUCKET --recursive || true
            fi

            aws cloudformation delete-stack \
                --stack-name $STACK_NAME \
                --region $REGION

            echo "Waiting for stack deletion..."
            aws cloudformation wait stack-delete-complete \
                --stack-name $STACK_NAME \
                --region $REGION

            echo -e "${GREEN}Stack deleted successfully!${NC}"
        else
            echo "Cancelled."
        fi
        ;;

    status)
        echo -e "${YELLOW}Stack Status:${NC}"
        aws cloudformation describe-stacks \
            --stack-name $STACK_NAME \
            --region $REGION \
            --query 'Stacks[0].StackStatus' \
            --output text
        ;;

    outputs)
        echo -e "${YELLOW}Stack Outputs:${NC}"
        aws cloudformation describe-stacks \
            --stack-name $STACK_NAME \
            --region $REGION \
            --query 'Stacks[0].Outputs[*].[OutputKey,OutputValue]' \
            --output table
        ;;

    frontend)
        echo -e "${YELLOW}Deploying frontend to S3...${NC}"

        # Build frontend
        cd ../frontend
        npm run build

        # Get bucket name
        FRONTEND_BUCKET=$(aws cloudformation describe-stacks \
            --stack-name $STACK_NAME \
            --region $REGION \
            --query 'Stacks[0].Outputs[?OutputKey==`FrontendBucketName`].OutputValue' \
            --output text)

        # Sync to S3
        aws s3 sync dist/ s3://$FRONTEND_BUCKET --delete

        # Invalidate CloudFront cache
        DISTRIBUTION_ID=$(aws cloudformation describe-stacks \
            --stack-name $STACK_NAME \
            --region $REGION \
            --query 'Stacks[0].Outputs[?OutputKey==`CloudFrontDistributionId`].OutputValue' \
            --output text)

        aws cloudfront create-invalidation \
            --distribution-id $DISTRIBUTION_ID \
            --paths "/*"

        echo -e "${GREEN}Frontend deployed!${NC}"

        # Get CloudFront URL
        CF_DOMAIN=$(aws cloudformation describe-stacks \
            --stack-name $STACK_NAME \
            --region $REGION \
            --query 'Stacks[0].Outputs[?OutputKey==`CloudFrontDomainName`].OutputValue' \
            --output text)

        echo "Access your app at: https://${CF_DOMAIN}"
        ;;

    *)
        echo "Usage: $0 [environment] [action]"
        echo ""
        echo "Environments: staging, production"
        echo ""
        echo "Actions:"
        echo "  deploy   - Deploy CloudFormation stack"
        echo "  destroy  - Delete CloudFormation stack"
        echo "  status   - Show stack status"
        echo "  outputs  - Show stack outputs"
        echo "  frontend - Build and deploy frontend to S3"
        ;;
esac
