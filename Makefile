#!/usr/bin/make -f
# Makefile for local development tasks (start OpenSearch, manage deps)

.PHONY: up down restart stack-status env-init es-api-key start services stop local infra local-stop local-down stack-up stack-down stack-logs contracts-sync deps uv-sync uv-test worker worker-index worker-maintenance worker-monitor beat ingest-service-install ingest-service-uninstall ingest-service-status status health-check backend-api frontend-dev help

COMPOSE := docker compose
API_URL ?= http://localhost:8000
.PHONY: stack-capacity ensure-ollama
# Every schedule always has its worker: operations, analytics and backup, plus the scheduler.
override STACK_PROFILES := operations,analytics,scheduler,backup
export COMPOSE_PROFILES = $(STACK_PROFILES)

# Compose owns all managed application processes.
up start services local: stack-up

down stop: stack-down

restart:
	@$(MAKE) stack-down
	@$(MAKE) stack-up

stack-status: require-docker
	@cd elastic-start-local && $(COMPOSE) ps
	@$(COMPOSE) -f docker-compose.fullstack.yml ps

env-init:
	@uv run python scripts/bootstrap_env.py init

# Creates a new key; `make local` runs it only when .env has none.
es-api-key:
	@uv run python scripts/bootstrap_env.py api-key

infra: env-init
	@echo "Starting local OpenSearch stack..."
	@$(MAKE) ensure-docker
	@cd elastic-start-local && $(COMPOSE) up -d --wait --wait-timeout 180 --remove-orphans
	@echo "OpenSearch stack started."

status:
	@curl --fail --show-error --silent --max-time 30 "$(API_URL)/api/v1/admin/system-status"
	@printf '\n'

health-check:
	@curl --fail --show-error --silent --max-time 30 "$(API_URL)/ready"
	@printf '\n'

local-down: require-docker
	@echo "Stopping local OpenSearch stack..."
	@cd elastic-start-local && $(COMPOSE) down --volumes --remove-orphans
	@echo "OpenSearch stack stopped."

local-stop: require-docker
	@echo "Stopping local OpenSearch containers (volumes preserved)..."
	@cd elastic-start-local && $(COMPOSE) stop
	@echo "OpenSearch containers stopped; volumes preserved."

stack-up:
	@sh scripts/stack.sh check
	@echo "Starting Compose stack with profiles: $(STACK_PROFILES)"
	@$(MAKE) env-init ensure-docker
	@$(MAKE) stack-capacity
	@$(MAKE) ensure-ollama
	@$(MAKE) infra
	@grep -Eq '^ELASTIC_API_KEY[[:space:]]*=[[:space:]]*[^[:space:]]' .env || $(MAKE) es-api-key
	@$(COMPOSE) -f docker-compose.fullstack.yml up -d --build --wait --wait-timeout 180 --renew-anon-volumes --remove-orphans
	@$(COMPOSE) -f docker-compose.fullstack.yml exec -T backend python scripts/ensure_ollama.py --check-only
	@echo "Full stack started: frontend=http://localhost:5173 backend=http://$$($(COMPOSE) -f docker-compose.fullstack.yml port backend 8000)"

ensure-ollama:
	@uv run --frozen python scripts/ensure_ollama.py

stack-capacity: require-docker
	@uv run --frozen python scripts/check_stack_capacity.py --profiles "$(STACK_PROFILES)"

stack-down: require-docker
	@echo "Stopping full container stack..."
	@$(COMPOSE) -f docker-compose.fullstack.yml down --remove-orphans
	@$(MAKE) local-stop
	@echo "Full stack stopped."

# Fetches bills the GovInfo files lack: make repair-bills CONGRESS=119 BILLS="hr1 s2"
.PHONY: repair-bills
repair-bills: require-docker
	@test -n "$(CONGRESS)" || (echo 'Usage: make repair-bills CONGRESS=119 [BILLS="hr1 s2"]'; exit 2)
	@$(COMPOSE) -f docker-compose.fullstack.yml exec -T worker-operations python scripts/repair_bills.py --congress "$(CONGRESS)" $(BILLS)

stack-logs: require-docker
	@$(COMPOSE) -f docker-compose.fullstack.yml logs -f --tail=200

contracts-sync:
	npm --prefix frontend/app run contracts:generate


.PHONY: ensure-docker check-compose require-docker
check-compose:
	@docker compose version >/dev/null 2>&1 || (echo "Docker Compose v2 is required."; exit 1)

require-docker: check-compose
	@docker info >/dev/null 2>&1 || (echo "Docker is not running."; exit 1)

ensure-docker: check-compose
	@if ! docker info >/dev/null 2>&1; then \
		if [ "$$(uname)" = "Darwin" ]; then \
			echo "Docker daemon not running. Attempting to start Docker Desktop..."; \
			open -a Docker || true; \
			SECS=0; until docker info >/dev/null 2>&1 || [ $$SECS -ge 120 ]; do sleep 2; SECS=$$((SECS+2)); echo "waiting for docker... ($$SECS)s"; done; \
			if ! docker info >/dev/null 2>&1; then \
				echo "Timed out waiting for Docker daemon; please start Docker Desktop manually."; exit 1; \
			fi; \
		else \
			echo "Docker daemon not running; please start Docker."; exit 1; \
		fi; \
	fi


# Install dependencies using uv (reads pyproject.toml, creates .venv + uv.lock)
deps: uv-sync

uv-sync:
	@command -v uv >/dev/null 2>&1 || (echo "uv not found; install with: brew install uv"; exit 1)
	@echo "Running uv sync..."
	uv sync --all-extras
	@echo "Done. Activate with: source .venv/bin/activate"

# Run tests via uv (no need to activate .venv manually)
uv-test:
	uv run pytest -q

worker:
	uv run celery -A cdm.workers.celery_app:celery_app worker --hostname=ingest@%h --pool=prefork --concurrency=8 --max-tasks-per-child=50 --loglevel=INFO --queues=congress-ingest

worker-index:
	uv run celery -A cdm.workers.celery_app:celery_app worker --hostname=index@%h --pool=prefork --concurrency=4 --max-tasks-per-child=200 --loglevel=INFO --queues=congress-index

worker-maintenance:
	uv run celery -A cdm.workers.celery_app:celery_app worker --hostname=maintenance@%h --pool=prefork --concurrency=1 --max-tasks-per-child=50 --loglevel=INFO --queues=congress-maintenance

worker-monitor:
	@curl --fail --show-error --silent --max-time 30 "$(API_URL)/api/v1/admin/ingest-progress"
	@printf '\n'

beat:
	uv run celery -A cdm.workers.beat:beat_app beat --loglevel=INFO

ingest-service-install ingest-service-uninstall ingest-service-status:
	@printf 'Managed services use Compose. Use make up and make stack-status; see documentation/OPERATIONS_RUNBOOK.md.\n' >&2
	@exit 1

backend-api:
	uv run uvicorn cdm.backend.app:app --host 0.0.0.0 --port 8000 --reload

frontend-dev:
	cd frontend/app && npm install && npm run dev

help:
	@printf "Available targets:\n"
	@printf "  local/up/start/services - Start everything: infrastructure, Ollama, API/UI, workers and every scheduled refresh\n"
	@printf "  down/stop   - Stop the Compose stack and preserve Docker volumes\n"
	@printf "  infra       - Start only local infrastructure (Elasticsearch, Redis, RabbitMQ)\n"
	@printf "  local-stop  - Stop containers while preserving Docker volumes\n"
	@printf "  local-down  - Stop containers and remove Docker volumes\n"
	@printf "  deps        - Alias for uv-sync\n"
	@printf "  uv-sync     - Install deps via uv into .venv (reads pyproject.toml)\n"
	@printf "  uv-test     - Run pytest via uv run\n"
	@printf "  worker      - Start a foreground ingestion worker (isolated development only)\n"
	@printf "  worker-monitor - Fetch current ingest progress from the API\n"
	@printf "  beat        - Start the daily Celery scheduler\n"
	@printf "  status      - Fetch indexed counts and durable job summary from the API\n"
	@printf "  health-check- Check API/search readiness (not full-system health)\n"
	@printf "  backend-api - Start FastAPI backend (reload)\n"
	@printf "  frontend-dev- Install frontend deps and run Vite dev server\n"
	@printf "  stack-up    - Start full containerized stack (infra, api, worker, beat, frontend)\n"
	@printf "  stack-down  - Stop full containerized stack\n"
	@printf "  stack-logs  - Tail logs for full containerized stack\n"
	@printf "  stack-capacity - Read-only memory/disk admission check for the fixed profiles\n"
	@printf "  ensure-ollama - Start/reuse native Ollama and verify the configured label model\n"
	@printf "  contracts-sync - Regenerate frontend API types from backend OpenAPI\n"
