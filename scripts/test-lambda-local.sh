#!/bin/bash

# Test Lambda functions in LocalStack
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

echo -e "${GREEN}🧪 Testing Lambda functions in LocalStack...${NC}"

# Check if LocalStack is running
if ! curl -s "$LOCALSTACK_ENDPOINT/_localstack/health" | grep -q '"lambda": "running"'; then
    echo -e "${RED}❌ LocalStack is not running. Please start it first.${NC}"
    exit 1
fi

# Test Warmup Lambda
echo -e "${YELLOW}🔥 Testing Warmup Lambda...${NC}"
echo '{"prompt_id": "test-123", "prompt_text": "modern kitchen design", "warmup_mode": "quick", "max_pins": 5}' > /tmp/warmup-payload.json
aws --endpoint-url="$LOCALSTACK_ENDPOINT" lambda invoke \
    --function-name oleve-warmup \
    --payload file:///tmp/warmup-payload.json \
    --cli-binary-format raw-in-base64-out \
    --region "$AWS_REGION" \
    /tmp/warmup-response.json

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Warmup Lambda test passed${NC}"
    cat /tmp/warmup-response.json
else
    echo -e "${RED}❌ Warmup Lambda test failed${NC}"
fi

echo ""

# Test Scraping Lambda
echo -e "${YELLOW}🕷️ Testing Scraping Lambda...${NC}"
echo '{"prompt_id": "test-123", "prompt_text": "modern kitchen design", "max_pins": 5}' > /tmp/scraping-payload.json
aws --endpoint-url="$LOCALSTACK_ENDPOINT" lambda invoke \
    --function-name oleve-scraping \
    --payload file:///tmp/scraping-payload.json \
    --cli-binary-format raw-in-base64-out \
    --region "$AWS_REGION" \
    /tmp/scraping-response.json

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Scraping Lambda test passed${NC}"
    cat /tmp/scraping-response.json
else
    echo -e "${RED}❌ Scraping Lambda test failed${NC}"
fi

echo ""

# Test Validation Lambda
echo -e "${YELLOW}🤖 Testing Validation Lambda...${NC}"
echo '{"prompt_id": "test-123", "pin_data": {"image_url": "https://example.com/image.jpg", "pin_url": "https://pinterest.com/pin/123", "title": "Modern Kitchen", "description": "Beautiful modern kitchen design"}, "prompt_text": "modern kitchen design"}' > /tmp/validation-payload.json
aws --endpoint-url="$LOCALSTACK_ENDPOINT" lambda invoke \
    --function-name oleve-validation \
    --payload file:///tmp/validation-payload.json \
    --cli-binary-format raw-in-base64-out \
    --region "$AWS_REGION" \
    /tmp/validation-response.json

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Validation Lambda test passed${NC}"
    cat /tmp/validation-response.json
else
    echo -e "${RED}❌ Validation Lambda test failed${NC}"
fi

echo ""

# Test SQS Queues
echo -e "${YELLOW}📦 Testing SQS Queues...${NC}"

# Send message to warmup queue
aws --endpoint-url="$LOCALSTACK_ENDPOINT" sqs send-message \
    --queue-url "$LOCALSTACK_ENDPOINT/000000000000/oleve-warmup-queue" \
    --message-body '{"prompt_id": "test-456", "prompt_text": "cozy living room", "warmup_mode": "full", "max_pins": 10}' \
    --region "$AWS_REGION"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ SQS message sent successfully${NC}"
else
    echo -e "${RED}❌ SQS message failed${NC}"
fi

echo ""

# Test S3 Buckets
echo -e "${YELLOW}🪣 Testing S3 Buckets...${NC}"

# Upload test file to results bucket
echo "Test file content" > /tmp/test-file.txt
aws --endpoint-url="$LOCALSTACK_ENDPOINT" s3 cp \
    /tmp/test-file.txt \
    s3://oleve-results/test/test-file.txt \
    --region "$AWS_REGION"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ S3 upload successful${NC}"
    
    # List bucket contents
    aws --endpoint-url="$LOCALSTACK_ENDPOINT" s3 ls \
        s3://oleve-results/ \
        --region "$AWS_REGION"
else
    echo -e "${RED}❌ S3 upload failed${NC}"
fi

# Clean up
rm -f /tmp/test-file.txt
rm -f /tmp/*-response.json
rm -f /tmp/*-payload.json

echo ""
echo -e "${GREEN}🎉 All tests completed!${NC}"

echo -e "${YELLOW}💡 Next steps:${NC}"
echo -e "  1. Start the full application: docker-compose -f docker-compose.aws-local.yml up -d"
echo -e "  2. Access the application: http://localhost"
echo -e "  3. Create a prompt and test the full pipeline"
