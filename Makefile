.PHONY: help install dev test lint format migrate run clean docker-up docker-down

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install production dependencies
	uv sync --no-dev

dev: ## Install all dependencies (including dev)
	uv sync

test: ## Run unit tests
	uv run pytest tests/ -m "not integration and not slow" -v

test-all: ## Run all tests including integration
	uv run pytest tests/ -v

test-cov: ## Run tests with coverage report
	uv run pytest tests/ --cov=mail_assistant --cov-report=html --cov-report=term -v

lint: ## Run linter
	uv run ruff check src/ tests/

format: ## Format code
	uv run ruff format src/ tests/
	uv run ruff check --fix src/ tests/

migrate: ## Run database migrations
	uv run alembic upgrade head

migrate-create: ## Create a new migration (usage: make migrate-create MSG="description")
	uv run alembic revision --autogenerate -m "$(MSG)"

migrate-down: ## Rollback one migration
	uv run alembic downgrade -1

run: ## Start the API server
	uv run mail-assistant

docker-up: ## Start infrastructure (PostgreSQL + Redis)
	docker compose up -d

docker-down: ## Stop infrastructure
	docker compose down

docker-reset: ## Stop infrastructure and remove volumes
	docker compose down -v

clean: ## Remove build artifacts and caches
	rm -rf build/ dist/ *.egg-info htmlcov/ .coverage .pytest_cache __pycache__
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

check: lint test ## Run lint and tests
