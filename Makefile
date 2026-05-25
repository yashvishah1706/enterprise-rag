.PHONY: dev frontend docker-up db-init test lint clean

dev:
	uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

frontend:
	cd frontend && npm run dev

docker-up:
	docker-compose up --build

docker-down:
	docker-compose down

db-init:
	psql "$$DATABASE_URL" -f backend/db/schema.sql

test:
	python -m pytest tests/ -v --tb=short

lint:
	ruff check backend/

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true
	find . -name "*.pyc" -delete 2>/dev/null; true

deploy:
	gcloud builds submit --config cloudbuild.yaml
