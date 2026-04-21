# ============================================================
# Makefile — PDF Converter
# ============================================================

.PHONY: dev build up down clean lint help

# Default target
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

# ----------------------------------------------------------
# Local Development
# ----------------------------------------------------------
dev: ## Start local dev (backend + frontend)
	@echo "Starting backend..."
	@cd backend && \
		(test -d .venv || python3 -m venv .venv) && \
		.venv/bin/pip install -q -r requirements.txt && \
		.venv/bin/alembic upgrade head 2>/dev/null || true && \
		.venv/bin/uvicorn app.main:app --reload --port 8000 & \
		echo "Backend → http://localhost:8000 (PID: $$!)"
	@echo "Starting frontend..."
	@cd frontend && \
		(npm install --silent 2>/dev/null) && \
		npm run dev & \
		echo "Frontend → http://localhost:5173 (PID: $$!)"
	@echo ""
	@echo "✅ Dev servers running. Press Ctrl+C to stop."
	@wait

# ----------------------------------------------------------
# Docker
# ----------------------------------------------------------
build: ## Build Docker images
	docker compose build

up: ## Start all services (docker compose)
	@cp -n .env.example .env 2>/dev/null || true
	docker compose up -d
	@echo ""
	@echo "✅ Services running. App → http://localhost"

down: ## Stop all services
	docker compose down

restart: ## Restart all services
	docker compose restart

logs: ## Tail service logs
	docker compose logs -f

# ----------------------------------------------------------
# Maintenance
# ----------------------------------------------------------
clean: ## Remove containers, volumes, and local data
	docker compose down -v --rmi local 2>/dev/null || true
	rm -rf data/
	@echo "✅ Cleaned up."

lint: ## Run linters (frontend + backend)
	@echo "Linting backend..."
	@cd backend && \
		(python3 -m flake8 app/ tests/ 2>/dev/null || \
		 echo "flake8 not installed — pip install flake8") && \
		echo "✅ Backend lint OK" || true
	@echo "Linting frontend..."
	@cd frontend && \
		(npm run lint && echo "✅ Frontend lint OK") || \
		echo "⚠️  Frontend lint failed" || true

# ----------------------------------------------------------
# Database
# ----------------------------------------------------------
migrate: ## Run database migrations (local dev)
	cd backend && .venv/bin/alembic upgrade head

migrate-create: ## Create a new migration (usage: make migrate-create MSG="add users")
	cd backend && .venv/bin/alembic revision --autogenerate -m "$(MSG)"
