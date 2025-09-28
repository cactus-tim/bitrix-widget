# Makefile for Bitrix24 Chat Widget Docker Management

.PHONY: help build up down logs clean dev test health

# Default target
help:
	@echo "Bitrix24 Chat Widget - Docker Management"
	@echo ""
	@echo "Available commands:"
	@echo "  build     - Build all Docker images"
	@echo "  up        - Start all services (production)"
	@echo "  down      - Stop all services"
	@echo "  dev       - Start development environment"
	@echo "  test      - Start with mock N8N for testing"
	@echo "  logs      - Show logs from all services"
	@echo "  health    - Check health status of all services"
	@echo "  clean     - Clean up containers, images, and volumes"
	@echo "  restart   - Restart all services"
	@echo ""

# Build all images
build:
	@echo "Building Docker images..."
	docker-compose build

# Start production environment
up:
	@echo "Starting production environment..."
	docker-compose up -d
	@echo "Services started. Frontend: http://localhost:3000, Backend: http://localhost:8000"

# Stop all services
down:
	@echo "Stopping all services..."
	docker-compose down

# Start development environment
dev:
	@echo "Starting development environment..."
	docker-compose -f docker-compose.dev.yml up -d
	@echo "Development environment started with hot reload enabled"

# Start with testing profile (includes mock N8N)
test:
	@echo "Starting test environment with mock N8N..."
	docker-compose --profile testing up -d
	@echo "Test environment started. Mock N8N: http://localhost:8001"

# Show logs
logs:
	docker-compose logs -f

# Show logs for specific service
logs-backend:
	docker-compose logs -f backend

logs-frontend:
	docker-compose logs -f frontend

# Check health status
health:
	@echo "Checking service health..."
	docker-compose ps

# Restart services
restart: down up

# Clean up everything
clean:
	@echo "Cleaning up Docker resources..."
	docker-compose down -v --remove-orphans
	docker system prune -f
	@echo "Cleanup completed"

# Force rebuild without cache
rebuild:
	@echo "Rebuilding images without cache..."
	docker-compose build --no-cache

# Show service status
status:
	docker-compose ps

# Execute shell in backend container
shell-backend:
	docker-compose exec backend bash

# Execute shell in frontend container
shell-frontend:
	docker-compose exec frontend sh

# Run tests in backend
test-backend:
	docker-compose exec backend python -m pytest

# Check backend API health
check-api:
	@echo "Checking backend API..."
	curl -f http://localhost:8000/health || echo "Backend API not responding"

# Check frontend health
check-frontend:
	@echo "Checking frontend..."
	curl -f http://localhost:3000/health || echo "Frontend not responding"

# Full health check
check-all: check-api check-frontend
	@echo "Health check completed"

# Development helpers
dev-logs:
	docker-compose -f docker-compose.dev.yml logs -f

dev-down:
	docker-compose -f docker-compose.dev.yml down

dev-restart: dev-down dev

# Production helpers
prod-logs:
	docker-compose logs -f

prod-restart: down up

# Backup volumes
backup:
	@echo "Creating backup of Redis data..."
	docker run --rm -v bitrix24-widget_redis_data:/data -v $(PWD):/backup alpine tar czf /backup/redis_backup_$(shell date +%Y%m%d_%H%M%S).tar.gz -C /data .

# Restore volumes (usage: make restore BACKUP=redis_backup_20231201_120000.tar.gz)
restore:
	@if [ -z "$(BACKUP)" ]; then echo "Usage: make restore BACKUP=filename.tar.gz"; exit 1; fi
	@echo "Restoring Redis data from $(BACKUP)..."
	docker run --rm -v bitrix24-widget_redis_data:/data -v $(PWD):/backup alpine tar xzf /backup/$(BACKUP) -C /data
