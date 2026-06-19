.PHONY: help setup build up down logs stop clean run-pipeline test validate docs

help:
	@echo "Metadata Platform - Available Commands"
	@echo "======================================"
	@echo ""
	@echo "Setup and Deployment:"
	@echo "  make setup       - Initialize environment and start services"
	@echo "  make build       - Build Docker images"
	@echo "  make up          - Start all services"
	@echo "  make down        - Stop all services"
	@echo ""
	@echo "Development:"
	@echo "  make logs        - View API and database logs"
	@echo "  make logs-api    - View API logs"
	@echo "  make logs-db     - View database logs"
	@echo "  make logs-pipe   - View pipeline logs"
	@echo ""
	@echo "Pipeline Operations:"
	@echo "  make run-pipeline - Execute data processing pipeline"
	@echo "  make stop        - Stop services"
	@echo ""
	@echo "Testing and Validation:"
	@echo "  make test        - Run API validation tests"
	@echo "  make validate    - Full system validation"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean       - Remove all containers and volumes"
	@echo "  make clean-data  - Remove processed data"
	@echo ""
	@echo "Documentation:"
	@echo "  make docs        - Open documentation"

setup:
	@echo "Setting up environment..."
	@bash setup.sh

build:
	@echo "Building Docker images..."
	docker-compose build --no-cache

up:
	@echo "Starting services..."
	docker-compose up -d
	@echo "Waiting for services to be ready..."
	@sleep 10
	@echo "Services started successfully!"
	@echo "API: http://localhost:5000"
	@echo "Database: localhost:5432"

down:
	@echo "Stopping services..."
	docker-compose down

logs:
	docker-compose logs -f

logs-api:
	docker-compose logs -f api

logs-db:
	docker-compose logs -f db

logs-pipe:
	docker-compose logs -f pipeline

run-pipeline:
	@echo "Running data processing pipeline..."
	docker-compose run --rm \
		-e METADATA_API_URL=http://api:5000 \
		pipeline python run_pipeline.py

stop:
	@echo "Stopping services..."
	docker-compose down

test:
	@echo "Running API validation tests..."
	@if [ -f tests/validate_api.py ]; then \
		python tests/validate_api.py; \
	else \
		echo "Test script not found"; \
	fi

validate:
	@echo "Full system validation..."
	@echo "Checking services..."
	docker-compose ps
	@echo ""
	@echo "Running API health check..."
	@curl -f http://localhost:5000/health || echo "API not responding"
	@echo ""
	@echo "Running pipeline..."
	@$(MAKE) run-pipeline
	@echo ""
	@echo "Running tests..."
	@$(MAKE) test

clean:
	@echo "Cleaning up all containers and volumes..."
	docker-compose down -v
	@rm -rf data/processed_*.csv
	@echo "Cleanup complete!"

clean-data:
	@echo "Cleaning up processed data..."
	@rm -rf data/processed_*.csv
	@echo "Data cleanup complete!"

docs:
	@echo "Opening documentation..."
	@if command -v xdg-open > /dev/null; then \
		xdg-open README.md; \
	elif command -v open > /dev/null; then \
		open README.md; \
	else \
		echo "Please open README.md manually"; \
	fi

# Development commands
shell-api:
	@echo "Entering API container shell..."
	docker-compose exec api /bin/bash

shell-db:
	@echo "Connecting to database..."
	docker-compose exec db psql -U metadata_user -d metadata_db

shell-pipeline:
	@echo "Entering pipeline container shell..."
	docker-compose exec pipeline /bin/bash

# Debugging
debug-api:
	@echo "Starting API in debug mode..."
	docker-compose exec api python -m pdb app.py

status:
	@echo "Service Status:"
	@docker-compose ps
	@echo ""
	@echo "API Health:"
	@curl -s http://localhost:5000/health | python -m json.tool || echo "API not accessible"
