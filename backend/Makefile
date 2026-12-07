UV ?= $(shell command -v uv 2>/dev/null || echo $(HOME)/.local/bin/uv)
HOST ?= 127.0.0.1
PORT ?= 8091

.DEFAULT_GOAL := help
.PHONY: help sync install lock run dev test test-verbose health clean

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

health: ## Check a running server
	curl -fsS http://$(HOST):$(PORT)/health

clean: ## Remove Python and pytest caches
	find . -path ./.venv -prune -o -type d -name '__pycache__' -exec rm -rf {} +
	rm -rf .pytest_cache
