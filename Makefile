.PHONY: up down build logs shell-backend shell-db migrate test lint format

# ── Docker ────────────────────────────────────────────────────
up:
	docker compose up -d --build

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

logs-backend:
	docker compose logs -f backend

logs-worker:
	docker compose logs -f celery_worker

# ── DB ────────────────────────────────────────────────────────
migrate:
	docker compose exec backend alembic upgrade head

migrate-down:
	docker compose exec backend alembic downgrade -1

migrate-history:
	docker compose exec backend alembic history --verbose

# ── Shells ────────────────────────────────────────────────────
shell-backend:
	docker compose exec backend bash

shell-db:
	docker compose exec postgres psql -U postgres -d tgsaas

# ── Tests ─────────────────────────────────────────────────────
test:
	cd backend && pip install -q -r requirements-test.txt && \
	pytest tests/ -v --cov=app --cov-report=term-missing

test-fast:
	cd backend && pytest tests/ -v -x

# ── Code quality ─────────────────────────────────────────────
lint:
	cd backend && python -m ruff check app/ tests/
	cd frontend && npx tsc --noEmit

format:
	cd backend && python -m ruff format app/ tests/
	cd frontend && npx prettier --write "src/**/*.{ts,tsx}"

# ── Session helper ────────────────────────────────────────────
session:
	python get_session.py

# ── Full reset ────────────────────────────────────────────────
reset:
	docker compose down -v
	docker compose up -d --build
	sleep 5
	docker compose exec backend alembic upgrade head
	@echo "✓ Stack reset complete"
