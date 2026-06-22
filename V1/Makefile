.PHONY: setup init-db seed validate test backend frontend docker-up backup restore

setup:
	cp -n .env.example .env || true
	cd backend && pip install -r requirements.txt

init-db:
	cd backend && python scripts/init_db.py

seed:
	cd backend && python scripts/seed.py

validate:
	cd backend && python -c "from app.db.session import SessionLocal; from scripts.validate_slugs import validate_all; db=SessionLocal(); print(validate_all(db, limit=30)); db.close()"

test:
	cd backend && CONNECTOR_MOCK_MODE=true pytest -q

backend:
	cd backend && uvicorn app.main:app --reload --port 8000

worker:
	cd backend && celery -A app.workers.celery_app.celery_app worker -l info

beat:
	cd backend && celery -A app.workers.celery_app.celery_app beat -l info

frontend:
	cd frontend && npm run dev

docker-up:
	docker compose up -d postgres redis

# Respaldo de la base (búsquedas, jobs, pipeline) a ./backups/
backup:
	mkdir -p backups
	docker compose exec -T postgres pg_dump -U postgres -d jobsearch --no-owner --no-privileges > backups/jobsearch_$$(date +%Y%m%d_%H%M%S).sql
	@echo "Backup creado en ./backups/"

# Restaurar el backup más reciente: make restore FILE=backups/archivo.sql
restore:
	cat $(FILE) | docker compose exec -T postgres psql -U postgres -d jobsearch
