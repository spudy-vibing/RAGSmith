.PHONY: help install dev-backend dev-frontend docker-up docker-down db-migrate db-upgrade test lint format clean

# Default target
help:
	@echo "RAGSmith Development Commands"
	@echo ""
	@echo "Setup:"
	@echo "  make install        Install all dependencies"
	@echo "  make docker-up      Start infrastructure (Postgres, Qdrant, Redis, Neo4j)"
	@echo "  make docker-down    Stop infrastructure"
	@echo ""
	@echo "Development:"
	@echo "  make dev-backend    Run backend development server"
	@echo "  make dev-frontend   Run frontend development server"
	@echo "  make dev            Run both backend and frontend"
	@echo ""
	@echo "Database:"
	@echo "  make db-migrate     Create new migration"
	@echo "  make db-upgrade     Apply migrations"
	@echo "  make db-downgrade   Rollback last migration"
	@echo ""
	@echo "Testing:"
	@echo "  make test           Run all tests"
	@echo "  make test-backend   Run backend tests"
	@echo "  make test-frontend  Run frontend tests"
	@echo ""
	@echo "Code Quality:"
	@echo "  make lint           Run linters"
	@echo "  make format         Format code"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean          Clean generated files"
	@echo "  make sec-download   Download SEC filings"

# Installation
install:
	cd backend && pip install -r requirements.txt
	cd frontend && npm install

# Docker infrastructure
docker-up:
	docker-compose up -d postgres qdrant redis neo4j

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

# Development servers
dev-backend:
	cd backend && uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

dev:
	@echo "Run 'make dev-backend' and 'make dev-frontend' in separate terminals"

# Database migrations
db-migrate:
	cd backend && alembic revision --autogenerate -m "$(msg)"

db-upgrade:
	cd backend && alembic upgrade head

db-downgrade:
	cd backend && alembic downgrade -1

db-reset:
	cd backend && alembic downgrade base && alembic upgrade head

# Testing
test: test-backend test-frontend

test-backend:
	cd backend && pytest -v --cov=app

test-frontend:
	cd frontend && npm test

# Code quality
lint:
	cd backend && ruff check . && mypy app
	cd frontend && npm run lint

format:
	cd backend && black . && isort .
	cd frontend && npm run format

# SEC data download
sec-download:
	cd backend && python scripts/download_sec_filings.py

# Clean
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name "node_modules" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
