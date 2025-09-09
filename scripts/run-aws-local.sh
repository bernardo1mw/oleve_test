#!/bin/bash

# Run Oleve with AWS architecture locally using LocalStack
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Starting Oleve with AWS Architecture (Local Development)${NC}"

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}📝 Creating .env file from template...${NC}"
    cp env.example .env
    echo -e "${RED}⚠️ Please edit .env file with your actual values before continuing!${NC}"
    echo -e "${YELLOW}Press Enter when ready to continue...${NC}"
    read
fi

# Load environment variables
source .env

# Check required environment variables
required_vars=("PINTEREST_USERNAME" "PINTEREST_PASSWORD" "GEMINI_API_KEY")
for var in "${required_vars[@]}"; do
    if [ -z "${!var}" ]; then
        echo -e "${RED}❌ Missing required environment variable: $var${NC}"
        echo -e "${YELLOW}Please set it in your .env file${NC}"
        exit 1
    fi
done

echo -e "${GREEN}✅ Environment variables loaded${NC}"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}❌ Docker is not running. Please start Docker first.${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Docker is running${NC}"

# Stop any existing containers
echo -e "${YELLOW}🛑 Stopping existing containers...${NC}"
docker compose -f docker-compose.aws-local.yml down

# Start LocalStack first
echo -e "${YELLOW}🏗️ Starting LocalStack...${NC}"
docker compose -f docker-compose.aws-local.yml up -d localstack

# Wait for LocalStack to be ready
echo -e "${YELLOW}⏳ Waiting for LocalStack to be ready...${NC}"
until curl -s "http://localhost:4566/_localstack/health" | grep -q '"lambda": "available"'; do
    echo "Waiting for LocalStack..."
    sleep 2
done

echo -e "${GREEN}✅ LocalStack is ready!${NC}"

# Setup LocalStack services
echo -e "${YELLOW}🔧 Setting up LocalStack services...${NC}"
./scripts/setup-localstack.sh

# Start all services
echo -e "${YELLOW}🚀 Starting all services...${NC}"
docker compose -f docker-compose.aws-local.yml up -d

# Wait for services to be ready
echo -e "${YELLOW}⏳ Waiting for services to be ready...${NC}"
sleep 10

# Deploy Lambda functions
echo -e "${YELLOW}⚡ Deploying Lambda functions...${NC}"
./scripts/deploy-lambda-local.sh

# Test the setup
echo -e "${YELLOW}🧪 Testing the setup...${NC}"
./scripts/test-lambda-local.sh

echo -e "${GREEN}🎉 Oleve with AWS Architecture is running locally!${NC}"

echo -e "${YELLOW}📋 Service Information:${NC}"
echo -e "${BLUE}Frontend:${NC} http://localhost"
echo -e "${BLUE}API:${NC} http://localhost:8000"
echo -e "${BLUE}LocalStack:${NC} http://localhost:4566"
echo -e "${BLUE}MongoDB:${NC} mongodb://localhost:27017"
echo -e "${BLUE}Redis:${NC} redis://localhost:6379"

echo -e "${YELLOW}📋 AWS Services (LocalStack):${NC}"
echo -e "${BLUE}SQS Queues:${NC} http://localhost:4566/000000000000/"
echo -e "${BLUE}S3 Buckets:${NC} oleve-results, oleve-static"
echo -e "${BLUE}Lambda Functions:${NC} oleve-warmup, oleve-scraping, oleve-validation"

echo -e "${YELLOW}💡 How to test:${NC}"
echo -e "  1. Open http://localhost in your browser"
echo -e "  2. Create a new prompt"
echo -e "  3. Watch the real-time progress"
echo -e "  4. Check results when completed"

echo -e "${YELLOW}🛑 To stop:${NC}"
echo -e "  docker compose -f docker-compose.aws-local.yml down"

echo -e "${YELLOW}📊 To view logs:${NC}"
echo -e "  docker compose -f docker-compose.aws-local.yml logs -f"

echo -e "${GREEN}🚀 Ready to go!${NC}"
