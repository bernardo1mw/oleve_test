#!/bin/bash

# Deploy Lambda functions to LocalStack for local development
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
LAMBDA_DIR="aws/lambda"
FUNCTIONS=("warmup" "scraping" "validation")

echo -e "${GREEN}🚀 Deploying Lambda functions to LocalStack...${NC}"

# Check if LocalStack is running
if ! curl -s "$LOCALSTACK_ENDPOINT/_localstack/health" | grep -q '"lambda": "available"'; then
    echo -e "${RED}❌ LocalStack is not running. Please start it first.${NC}"
    exit 1
fi

# Function to deploy a single Lambda function
deploy_function() {
    local function_name=$1
    local function_dir="$LAMBDA_DIR/$function_name"
    
    echo -e "${YELLOW}📦 Deploying $function_name function...${NC}"
    
    # Check if function directory exists
    if [ ! -d "$function_dir" ]; then
        echo -e "${RED}❌ Function directory $function_dir not found${NC}"
        return 1
    fi
    
    # Create deployment package
    cd "$function_dir"
    
    # Create ZIP file (simple version without dependencies for LocalStack)
    echo -e "${YELLOW}📦 Creating deployment package...${NC}"
    zip -r "../${function_name}-simple.zip" lambda_function.py
    
    cd - > /dev/null
    
    # Deploy to LocalStack
    echo -e "${YELLOW}☁️ Uploading to LocalStack Lambda...${NC}"
    
    # Try to create function first
    aws --endpoint-url="$LOCALSTACK_ENDPOINT" lambda create-function \
        --function-name "oleve-$function_name" \
        --runtime python3.11 \
        --role arn:aws:iam::000000000000:role/lambda-role \
        --handler lambda_function.lambda_handler \
        --zip-file "fileb://$LAMBDA_DIR/${function_name}-simple.zip" \
        --region "$AWS_REGION" \
        --timeout 900 \
        --memory-size 1024 \
        --region "$AWS_REGION" || \
    aws --endpoint-url="$LOCALSTACK_ENDPOINT" lambda update-function-code \
        --function-name "oleve-$function_name" \
        --zip-file "fileb://$LAMBDA_DIR/${function_name}-simple.zip" \
        --region "$AWS_REGION"
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ $function_name function deployed successfully${NC}"
    else
        echo -e "${RED}❌ Failed to deploy $function_name function${NC}"
        return 1
    fi
    
    # Clean up
    rm -f "$LAMBDA_DIR/${function_name}-simple.zip"
}

# Deploy all functions
for function in "${FUNCTIONS[@]}"; do
    deploy_function "$function"
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ Deployment failed for $function${NC}"
        exit 1
    fi
done

echo -e "${GREEN}🎉 All Lambda functions deployed successfully!${NC}"

# Display function information
echo -e "${YELLOW}📋 Function Information:${NC}"
for function in "${FUNCTIONS[@]}"; do
    echo -e "  - oleve-$function"
done

echo -e "${YELLOW}💡 Next steps:${NC}"
echo -e "  1. Test the functions: ./scripts/test-lambda-local.sh"
echo -e "  2. Start the full application: docker-compose -f docker-compose.aws-local.yml up -d"
echo -e "  3. Access the application: http://localhost"
