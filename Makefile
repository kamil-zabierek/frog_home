COMPOSE     = docker compose
COMPOSE_DEV = docker compose -f docker-compose.yml -f docker-compose.dev.yml
PORT       ?= 8090

.DEFAULT_GOAL := help

help: ## Lista komend
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[32m%-12s\033[0m %s\n", $$1, $$2}'

build: ## Zbuduj obrazy
	$(COMPOSE) build

up: ## Uruchom aplikację w tle (http://localhost:$(PORT))
	FROG_PORT=$(PORT) $(COMPOSE) up -d --build
	@echo "Frog Home działa: http://localhost:$(PORT)"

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
	$(COMPOSE) build backend
	$(COMPOSE) run --rm --no-deps backend sh -c "pytest -q && ruff check . && ruff format --check ."

test-frontend: ## Testy i lint frontendu
	docker run --rm -u $$(id -u):$$(id -g) -e HOME=/tmp -v $(CURDIR)/frontend:/app -w /app node:24-alpine \
		sh -c "npm ci --no-audit --no-fund --loglevel=error && npm run -s lint && npm test"

shell: ## Powłoka w kontenerze backendu
	$(COMPOSE) exec backend sh

backup: ## Kopia bazy do ./backups
	@mkdir -p backups && echo '*' > backups/.gitignore
	$(COMPOSE) exec -T backend cat /data/frog_home.db > backups/frog_home-$$(date +%Y%m%d-%H%M%S).db
	@ls -1t backups | head -1

restore: ## Przywróć bazę: make restore FILE=backups/xxx.db
	@test -n "$(FILE)" || (echo "Podaj FILE=..." && exit 1)
	$(COMPOSE) exec -T backend sh -c 'cat > /data/frog_home.db' < $(FILE)
	$(COMPOSE) restart backend

apk: ## Aplikacja na Androida → mobile/dist/frog-home.apk (adres serwera: mobile/.env)
	@test -f mobile/.env || test -n "$$FROG_SERVER_URL" || \
		(echo "Brak mobile/.env — skopiuj mobile/.env.example i wpisz adres serwera" && exit 1)
	docker build -t frog-home-apk mobile
	docker run --rm -u $$(id -u):$$(id -g) -e FROG_SERVER_URL \
		-v $(CURDIR)/mobile:/work -v $(CURDIR)/frontend/package.json:/frontend/package.json:ro frog-home-apk

.PHONY: help build up down restart logs ps dev test test-backend test-frontend shell backup restore apk
