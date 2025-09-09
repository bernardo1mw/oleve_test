#!/bin/bash

# Setup LocalStack AWS services for local development
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
LOCALSTACK_ENDPOINT="http://localhost:4566"
AWS_REGION="us-east-1"

echo -e "${GREEN}🚀 Setting up LocalStack AWS services...${NC}"

# Wait for LocalStack to be ready
echo -e "${YELLOW}⏳ Waiting for LocalStack to be ready...${NC}"
until curl -s "$LOCALSTACK_ENDPOINT/_localstack/health" | grep -q '"lambda": "available"'; do
    echo "Waiting for LocalStack..."
    sleep 2
done

echo -e "${GREEN}✅ LocalStack is ready!${NC}"

# Create SQS Queues
echo -e "${YELLOW}📦 Creating SQS queues...${NC}"

# Warmup Queue
aws --endpoint-url="$LOCALSTACK_ENDPOINT" sqs create-queue \
    --queue-name oleve-warmup-queue \
    --region "$AWS_REGION"

# Scraping Queue
aws --endpoint-url="$LOCALSTACK_ENDPOINT" sqs create-queue \
    --queue-name oleve-scraping-queue \
    --region "$AWS_REGION"

# Validation Queue
aws --endpoint-url="$LOCALSTACK_ENDPOINT" sqs create-queue \
    --queue-name oleve-validation-queue \
    --region "$AWS_REGION"

echo -e "${GREEN}✅ SQS queues created!${NC}"

# Create S3 Buckets
echo -e "${YELLOW}🪣 Creating S3 buckets...${NC}"

# Results Bucket
aws --endpoint-url="$LOCALSTACK_ENDPOINT" s3 mb \
    s3://oleve-results \
    --region "$AWS_REGION"

# Static Assets Bucket
aws --endpoint-url="$LOCALSTACK_ENDPOINT" s3 mb \
    s3://oleve-static \
    --region "$AWS_REGION"

echo -e "${GREEN}✅ S3 buckets created!${NC}"

# Create Lambda Functions (if needed)
echo -e "${YELLOW}⚡ Creating Lambda functions...${NC}"

# Note: Lambda functions will be created by the deploy script
# This is just a placeholder for the setup

echo -e "${GREEN}✅ Lambda functions ready for deployment!${NC}"

# Display queue URLs
echo -e "${YELLOW}📋 Queue URLs:${NC}"
echo -e "${BLUE}Warmup Queue:${NC} $LOCALSTACK_ENDPOINT/000000000000/oleve-warmup-queue"
echo -e "${BLUE}Scraping Queue:${NC} $LOCALSTACK_ENDPOINT/000000000000/oleve-scraping-queue"
echo -e "${BLUE}Validation Queue:${NC} $LOCALSTACK_ENDPOINT/000000000000/oleve-validation-queue"

echo -e "${YELLOW}📋 S3 Buckets:${NC}"
echo -e "${BLUE}Results Bucket:${NC} oleve-results"
echo -e "${BLUE}Static Assets Bucket:${NC} oleve-static"

echo -e "${GREEN}🎉 LocalStack setup completed successfully!${NC}"

echo -e "${YELLOW}💡 Next steps:${NC}"
echo -e "  1. Start the services: docker-compose -f docker-compose.aws-local.yml up -d"
echo -e "  2. Deploy Lambda functions: ./scripts/deploy-lambda-local.sh"
echo -e "  3. Test the application: http://localhost"
