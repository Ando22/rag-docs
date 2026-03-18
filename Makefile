SHELL := /bin/zsh

.PHONY: install backend-install frontend-install dev backend-dev frontend-dev lint test format clean

install: backend-install frontend-install

backend-install:
	cd backend && poetry install

frontend-install:
	cd frontend && npm install

dev:
	docker compose up

backend-dev:
	cd backend && poetry run docsrag serve --reload

build:
	docker compose build

frontend-dev:
	cd frontend && npm run dev

lint:
	cd backend && poetry run ruff check .
	cd backend && poetry run black --check .
	cd frontend && npm run lint

test:
	cd backend && poetry run pytest

format:
	cd backend && poetry run ruff check . --fix
	cd backend && poetry run black .
	cd frontend && npm run format

clean:
	rm -rf backend/.pytest_cache backend/.ruff_cache backend/.chroma backend/.data frontend/.next frontend/node_modules

reset:
	cd backend && poetry run docsrag reset
