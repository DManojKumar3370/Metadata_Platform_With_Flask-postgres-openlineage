#!/bin/bash
# Setup script for Metadata Platform
# This script initializes the development environment and starts all services

set -e

echo "================================"
echo "Metadata Platform Setup"
echo "================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo -e "${RED}Error: Docker is not installed${NC}"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}Error: Docker Compose is not installed${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Docker and Docker Compose found${NC}"
echo ""

# Create necessary directories
echo "Creating directories..."
mkdir -p data
mkdir -p logs
echo -e "${GREEN}✓ Directories created${NC}"
echo ""

# Check if .env exists, if not create from .env.example
if [ ! -f .env ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo -e "${GREEN}✓ .env file created${NC}"
fi
echo ""

# Build Docker images
echo "Building Docker images..."
docker-compose build --no-cache
echo -e "${GREEN}✓ Docker images built${NC}"
echo ""

# Start services
echo "Starting services..."
docker-compose up -d db
echo "Waiting for database to be ready..."
sleep 10

docker-compose up -d api
echo "Waiting for API to be ready..."
sleep 5

echo -e "${GREEN}✓ Services started${NC}"
echo ""

# Run health check
echo "Running health checks..."
for i in {1..5}; do
    if curl -f http://localhost:5000/health > /dev/null 2>&1; then
        echo -e "${GREEN}✓ API is healthy${NC}"
        break
    fi
    echo "Attempt $i/5: Waiting for API..."
    sleep 2
done

echo ""
echo "================================"
echo -e "${GREEN}Setup Complete!${NC}"
echo "================================"
echo ""
echo "Services running:"
echo "  - Database: localhost:5432"
echo "  - API: http://localhost:5000"
echo ""
echo "Next steps:"
echo "  1. Run the pipeline: docker-compose run --rm pipeline python run_pipeline.py"
echo "  2. Validate the system: python tests/validate_api.py"
echo "  3. View logs: docker-compose logs -f api"
echo "  4. Stop services: docker-compose down"
echo ""
