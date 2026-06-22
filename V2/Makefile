.PHONY: up down migrate seed test dev ingest validate-slugs install

up:
	docker compose up -d

down:
	docker compose down

migrate:
	cd backend && alembic upgrade head

seed: seed-stages seed-companies

seed-stages:
	cd backend && python -m scripts.seed_kanban_stages

seed-companies:
	cd backend && python -m scripts.seed_companies

validate-slugs:
	cd backend && python -m scripts.validate_slugs

ingest:
	cd backend && celery -A app.tasks.celery_app call app.tasks.ingestion_task.ingest_all_ats

install:
	cd backend && pip install -e ".[dev]"
	cd frontend && npm install

dev:
	@echo "Starting backend and frontend..."
	@make dev-backend & make dev-frontend

dev-backend:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend:
	cd frontend && npm run dev

dev-worker:
	cd backend && celery -A app.tasks.celery_app worker --loglevel=info

dev-beat:
	cd backend && celery -A app.tasks.celery_app beat --loglevel=info

test:
	cd backend && python -m pytest tests/ -v

setup: up install migrate seed
	@echo "Setup complete. Run 'make dev' to start."
