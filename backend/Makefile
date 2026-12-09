UV ?= $(shell command -v uv 2>/dev/null || echo $(HOME)/.local/bin/uv)
HOST ?= 127.0.0.1
PORT ?= 8091
DB_URL ?= sqlite:///./reportify.db
# The PostgreSQL suite clears and re-seeds this database. Point it at a
# disposable database, never at one holding real data.
TEST_DATABASE_URL ?= postgresql://sdip:sdip@127.0.0.1:5432/sdip_test

.DEFAULT_GOAL := help
.PHONY: help sync install lock run dev test test-verbose test-postgres test-integration health clean db-init db-reset

help: ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

sync: ## Install/sync dependencies (uv sync)
	$(UV) sync

install: sync ## Alias for sync

lock: ## Refresh uv.lock without installing
	$(UV) lock

run: ## Start the API without autoreload
	$(UV) run uvicorn app.main:app --host $(HOST) --port $(PORT)

dev: ## Start the API with autoreload
	$(UV) run uvicorn app.main:app --reload --host $(HOST) --port $(PORT)

test: ## Run the test suite
	$(UV) run pytest

test-verbose: ## Run tests with detailed output
	$(UV) run pytest -vv

test-postgres: ## Run the suite against PostgreSQL (clears TEST_DATABASE_URL)
	REPORTIFY_DATABASE_URL=$(TEST_DATABASE_URL) $(UV) run pytest

test-integration: ## Build and test the real docker-compose.yaml stack
	$(UV) run pytest --integration tests/integration

health: ## Check a running server
	curl -fsS http://$(HOST):$(PORT)/health

db-init: ## Create the local database and demo data if missing
	REPORTIFY_DATABASE_URL=$(DB_URL) $(UV) run python -c "from app.main import app"

db-reset: ## Delete the local SQLite database (asks first)
	@printf 'Delete the local database? [y/N] '; read ans; [ "$$ans" = y ] || exit 1; \
	rm -f reportify.db reportify.db-shm reportify.db-wal; echo "Removed reportify.db"

clean: ## Remove Python and pytest caches
	find . -path ./.venv -prune -o -type d -name '__pycache__' -exec rm -rf {} +
	rm -rf .pytest_cache
