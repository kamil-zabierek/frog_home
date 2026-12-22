COMPOSE     = docker compose
COMPOSE_DEV = docker compose -f docker-compose.yml -f docker-compose.dev.yml
NODE        = docker run --rm -u $$(id -u):$$(id -g) -e HOME=/tmp
DB          = /data/frog_home.db

# Ustawienia z .env (wzór: .env.example) — te same, które czyta docker compose.
-include .env
FROG_PORT ?= 8090
export FROG_PORT

.DEFAULT_GOAL := help

help: ## Lista komend
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[32m%-14s\033[0m %s\n", $$1, $$2}'

build: ## Zbuduj obrazy
	$(COMPOSE) build

up: ## Uruchom aplikację w tle (port: FROG_PORT, domyślnie 8090)
	$(COMPOSE) up -d --build --wait
	@echo "Frog Home działa: http://localhost:$(FROG_PORT)"

down: ## Zatrzymaj aplikację
	$(COMPOSE) down

restart: down up ## Restart

logs: ## Logi (Ctrl+C aby wyjść)
	$(COMPOSE) logs -f --tail=100

ps: ## Status kontenerów
	$(COMPOSE) ps

dev: ## Tryb deweloperski z hot reload (frontend :5173, API :8000)
	$(COMPOSE_DEV) up --build

test: test-backend test-frontend ## Testy i lint całości (w kontenerach)

test-backend: ## Testy i lint backendu
	docker build -q --target dev -t frog-home-backend-dev backend >/dev/null
	docker run --rm frog-home-backend-dev sh -c "pytest -q && ruff check . && ruff format --check ."

test-frontend: ## Testy i lint frontendu
	$(NODE) -v $(CURDIR)/frontend:/app -w /app node:24-alpine \
		sh -c "npm ci --no-audit --no-fund --loglevel=error && npm run -s lint && npm test"

shell: ## Powłoka w kontenerze backendu
	$(COMPOSE) exec backend sh

backup: ## Spójna kopia bazy do ./backups (także w trakcie pracy aplikacji)
	@mkdir -p backups && echo '*' > backups/.gitignore
	@file=backups/frog_home-$$(date +%Y%m%d-%H%M%S).db; \
		$(COMPOSE) exec -T backend python -m app.backup > $$file.tmp \
		&& mv $$file.tmp $$file && echo "Kopia: $$file" || (rm -f $$file.tmp; exit 1)

restore: ## Przywróć bazę: make restore FILE=backups/xxx.db
	@test -f "$(FILE)" || (echo "Podaj istniejący plik: make restore FILE=backups/xxx.db" && exit 1)
	@head -c 15 "$(FILE)" | grep -q "SQLite format 3" || (echo "$(FILE) nie jest bazą SQLite" && exit 1)
	$(COMPOSE) stop backend
	$(COMPOSE) run --rm --no-deps -T backend sh -c 'cat > $(DB) && rm -f $(DB)-journal $(DB)-wal $(DB)-shm' < "$(FILE)"
	$(COMPOSE) up -d --wait
	@echo "Przywrócono $(FILE)"

apk: ## Aplikacja na Androida → mobile/dist/frog-home.apk (adres serwera: mobile/.env)
	@test -f mobile/.env || test -n "$$FROG_SERVER_URL" || \
		(echo "Brak mobile/.env — skopiuj mobile/.env.example i wpisz adres serwera" && exit 1)
	docker build -t frog-home-apk mobile
	docker run --rm -u $$(id -u):$$(id -g) -e FROG_SERVER_URL \
		-v $(CURDIR)/mobile:/work -v $(CURDIR)/frontend/package.json:/frontend/package.json:ro frog-home-apk

.PHONY: help build up down restart logs ps dev test test-backend test-frontend shell backup restore apk
