.PHONY: dev lint coverage pre-commit sort deploy destroy deps unit infra integration e2e pipeline-tests docs build

# Detect OS and set appropriate commands
ifeq ($(OS),Windows_NT)
    # Windows
    DATE_CMD := powershell -Command "Get-Date -Format 'yyyyMMddHHmmss'"
    SED_CMD := sed -i
    RM_CMD := del /Q
    MKDIR_CMD := mkdir
    CP_CMD := copy
    PWD_CMD := cd
    SHELL := cmd
else
    # Unix-like systems (Linux, macOS)
    UNAME_S := $(shell uname -s)
    ifeq ($(UNAME_S),Darwin)
        # macOS
        DATE_CMD := date "+%Y%m%d%H%M%S"
        SED_CMD := sed -i '' -e
    else
        # Linux
        DATE_CMD := date "+%Y%m%d%H%M%S"
        SED_CMD := sed -i -e
    endif
    RM_CMD := rm -rf
    MKDIR_CMD := mkdir -p
    CP_CMD := cp -r
    PWD_CMD := pwd
    SHELL := /bin/bash
endif

# Set default shell
TIMESTAMP := $(shell $(DATE_CMD))

STAGE := $(shell poetry run python -c 'import os; print(os.getenv("STAGE"))')

SERVICE_NAME := $(shell poetry run python -c "from lexter_copilot.core.settings import get_config_file_by_stage; print(get_config_file_by_stage('base')['main']['SERVICE_NAME'])")
STACK_NAME := $(shell poetry run python -c "from lexter_copilot.core.settings import get_config_file_by_stage; print(get_config_file_by_stage()['main']['STACK_NAME'])")
ECR_REGISTRY := $(shell poetry run python -c "from lexter_copilot.core.settings import get_config_file_by_stage; print(get_config_file_by_stage()['main']['ECR_REGISTRY'])")

install-poetry:
	pipx install poetry
	poetry config virtualenvs.in-project true
	poetry self add poetry-plugin-export
	poetry self add poetry-plugin-shell

dev:
	pipx install poetry
	pipx install pre-commit
	pre-commit install
	pip install pyyaml
	poetry config virtualenvs.in-project true
	poetry self add poetry-plugin-export
	poetry self add poetry-plugin-shell
	poetry run pip install pyyaml
	poetry self update

shell:
	poetry shell

install:
	@echo "Installing system dependencies..."
	@if [ "$(OS)" = "Windows_NT" ]; then \
		echo "Please install ffmpeg manually on Windows"; \
	else \
		if [ "$(shell uname -s)" = "Darwin" ]; then \
			brew install ffmpeg; \
		else \
			sudo apt-get update && sudo apt-get install ffmpeg libsm6 libxext6 -y; \
		fi; \
	fi
	poetry run pip install pyyaml
	make install-deps

install-private-and-deps:
	poetry run pip install pyyaml
	make install-deps

deps:
	poetry export --only=main --without-hashes --format=requirements.txt > requirements_main.txt
	poetry export --only=api --without-hashes --format=requirements.txt > requirements_api.txt
	poetry export --only=worker --without-hashes --format=requirements.txt > requirements_worker.txt
	poetry export --only=front --without-hashes --format=requirements.txt > requirements_front.txt

install-deps:
	make deps
	poetry install --only dev
	poetry run pip install -r requirements_main.txt
	poetry run pip install gspread==6.2.1 google-genai==1.23.0
	poetry run pip install -r requirements_api.txt
	poetry run pip install -r requirements_worker.txt
	poetry run pip install -r requirements_front.txt
	poetry install

build:
	make deps
	$(RM_CMD) .build
	$(MKDIR_CMD) .build/apps
	$(CP_CMD) lexter_copilot .build/apps
	$(CP_CMD) Dockerfiles/Dockerfile* .build/apps
	$(CP_CMD) lexter_copilot/jobs/*/Dockerfile* .build/apps
	$(CP_CMD) requirements*.txt .build/apps
	$(CP_CMD) .config.template .build/apps

TEST_ARGS=--color=yes --cov=sf_ada_embeddings --cov-report=xml --cov-report=html -s -v

unit:
	@TARGET_TESTS="tests/unit/"; \
	if [ ! -z "$(1)" ]; then \
		TARGET_TESTS="$(1)"; \
	fi; \
	set -a; \
	STAGE=$(STAGE); \
	SKIP_GET_CFG_SECRETS=1 poetry run pytest --verbose $(TEST_ARGS) $$TARGET_TESTS

infra:
	make build
	poetry run pytest tests/infrastructure

integration:
	@TARGET_TESTS="tests/integration/"; \
	if [ ! -z "$(1)" ]; then \
		TARGET_TESTS="$(1)"; \
	fi; \
	set -a; . ./.env.$(STAGE); \
	poetry run pytest $(TEST_ARGS) $$TARGET_TESTS

e2e:
	@TARGET_TESTS="tests/e2e/"; \
	if [ ! -z "$(1)" ]; then \
		TARGET_TESTS="$(1)"; \
	fi; \
	@ENV_FILE="./.env"; \
	if [ ! -z "$(1)" ]; then \
		ENV_FILE="$(ENV_FILE)"; \
	fi; \
	set -a; . $$ENV_FILE; \
	poetry run pytest $(TEST_ARGS) $$TARGET_TESTS

docker-build:
	make build
	set -a; . ./.env; \
	docker build -t lexter-copilot-api .build/apps \
		--file .build/apps/Dockerfile.chat-api-local

docker-run:
	make docker-build
	docker run -ti --network host --env-file ./.env \
    	-v $(shell $(PWD_CMD)):/app lexter-copilot-api:latest

ngrok-run:
	ngrok_http_url=$$(ngrok http 8000 --log=stdout --log-level=info > /tmp/ngrok.log & sleep 2; cat /tmp/ngrok.log | grep -m 1 "url=https://" | grep -oP "url=\Khttps://[^\s]+"); \
	$(SED_CMD) "s#^API_URL=.*#API_URL=$$ngrok_http_url#" .env;

ngrok-kill:
	@if [ "$(OS)" = "Windows_NT" ]; then \
		taskkill /F /IM ngrok.exe 2>/dev/null || true; \
	else \
		kill $$(ps aux | grep ngrok | grep -v grep | awk '{print $$2}') 2>/dev/null || true; \
	fi

run-api:
	set -a; . ./.env; \
	poetry run uvicorn --host=0.0.0.0 --reload --reload-dir=lexter_copilot lexter_copilot.handlers.chat_api:app

run-front:
	set -a; . ./.env; \
	poetry run streamlit run lexter_copilot/front/🏠_Home.py

list:
	poetry run cdk list --app="python3 $(shell $(PWD_CMD))/app.py"

ecr-login:
	aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin ${ECR_REGISTRY}

docker-build-push:
	make build
	docker build -t $(ECR_REGISTRY)/$(STACK_NAME):$(IMAGE_TAG)-$(HANDLER_NAME) .build/apps \
		--file .build/apps/Dockerfile.$(HANDLER_NAME)
	docker push $(ECR_REGISTRY)/$(STACK_NAME):$(IMAGE_TAG)-$(HANDLER_NAME)
    echo "image=$(ECR_REGISTRY)/$(STACK_NAME):$(IMAGE_TAG)-$(HANDLER_NAME)" >> $(GITHUB_OUTPUT)

deploy:
	@VALID_STACKS="main front db ecr qa jobs"; \
	VALID=0; \
	for stack in $$VALID_STACKS; do \
		if [ "$(1)" = "$$stack" ]; then \
			VALID=1; \
			break; \
		fi; \
	done; \
	if [ $$VALID -eq 0 ]; then \
		echo "Invalid input. Please enter one of: $$VALID_STACKS"; \
		exit 1; \
	fi; \
	\
	if [ "$(1)" = "main" ]; then \
		STACK_NAME="${STACK_NAME}"; \
	else \
		STACK_NAME="${STACK_NAME}-$(1)"; \
	fi; \
	\
	make build; \
	echo "Deploying stack: $${STACK_NAME}"; \
	poetry run cdk deploy --app="python3 $(shell $(PWD_CMD))/app.py" \
		--require-approval=never $${STACK_NAME}; \
	\
	if [ "$(1)" = "front" ]; then \
		echo "Running cost optimization for front stack..."; \
		poetry run python scripts/update_service_count.py --desired-count 0 --use-config; \
	fi

deploy-local:
	make deploy 1=ecr
	make deploy 1=db
	make deploy-main
	make deploy-front

deploy-main:
	make ecr-login;
	make docker-build-push IMAGE_TAG=${TIMESTAMP} HANDLER_NAME=chat-api
	make docker-build-push IMAGE_TAG=${TIMESTAMP} HANDLER_NAME=check-files
	make docker-build-push IMAGE_TAG=${TIMESTAMP} HANDLER_NAME=chat-worker
	make docker-build-push IMAGE_TAG=${TIMESTAMP} HANDLER_NAME=error-callback
	GITHUB_SHA=${TIMESTAMP} make deploy 1=main

deploy-front:
	make ecr-login;
	make docker-build-push IMAGE_TAG=${TIMESTAMP} HANDLER_NAME=front;
	GITHUB_SHA=${TIMESTAMP} make deploy 1=front;

black:
	poetry run black -l 150 -v .

sort:
	poetry run isort $(shell $(PWD_CMD))

pre-commit:
	poetry run pre-commit run -a --show-diff-on-failure

complex:
	@echo "Running Radon"
	# poetry run radon cc -e 'tests/*,cdk.out/*' .
	@echo "Running xenon"
	# poetry run xenon --max-absolute B --max-modules A --max-average A -e 'tests/*,.venv/*,cdk.out/*' .

mypy-lint:
	# poetry run mypy --pretty ./lexter_copilot ./cdk ./tests

lint:
	@echo "Running flake8"
	poetry run flake8 lexter_copilot/* cdk/* tests/* --exclude patterns='build,cdk.json,cdk.context.json,*.yaml,build,.build,Dockerfile*,*.json'
	@echo "Running mypy"
	make mypy-lint

format: black sort pre-commit complex lint

sync-agents:
	aws s3 sync s3://backoffice-ml-worker-${1}/crud/agent/ s3://backoffice-ml-worker-${2}/crud/agent/

sync-to-s3:
	aws s3 sync ./lexter_copilot/data s3://lexter.nlp.ds.experiments/lexter_copilot/

sync-from-s3:
	aws s3 sync s3://lexter.nlp.ds.experiments/lexter_copilot/ ./lexter_copilot/data

list-s3:
	aws s3 ls --recursive s3://lexter.nlp.ds.experiments/lexter_copilot/ | tr -s ' ' | cut -d' ' -f4- | sed 's/^/    /'

# Temporary script to help test the piece
ut:
	poetry run python /workspaces/lexter-copilot-api/lexter_copilot/scripts/increase_ecs_tasks.py

tt:
	poetry run python /workspaces/lexter-copilot-api/lexter_copilot/agents_v2/pieces/agnostic_reply/v6/__init__.py

t1:
	poetry run python /workspaces/lexter-copilot-api/lexter_copilot/agents_v2/base.py

tw:
	poetry run python /workspaces/lexter-copilot-api/lexter_copilot/handlers/chat_worker.py

dz:
	poetry run python -c "from lexter_copilot.scripts.download_execution_data import download_execution_data; download_execution_data('$(1)')"

claim:
	poetry run python -m lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim \
		$(if $(agent_name),--agent_name "$(agent_name)") \
		$(if $(history),--history $(history)) \
		$(if $(stage),--stage "$(stage)") \
		$(if $(claim_id),--claim_id $(claim_id)) \
		$(if $(reset_config),--reset_config) \
		$(if $(force_ai_mode),--force_ai_mode) \
		$(if $(debug),--debug)

# Example:
# make claim claim_id="684307550dfad8c3d22f4414" \
#   history="chat_histories/chat_history_683ef92d4f817201a41325b9_20250703_212517.json" \
#   stage="ADMINISTRATIVE_CASE_INSTRUCTION" \
#   agent_name="Ask Docs to Client"

# Chat Simulation Helper
# Usage: make simulate [claim_id=...] [partner_id=...] [partner_channel_id=...] [template=...] [background="..."] [objective="..."] [max_turns=...] [no_reset=true] [no_save=true]
simulate:
	poetry run python -m lexter_copilot.services.chat_simulation run \
		$(if $(claim_id),--claim-id $(claim_id)) \
		$(if $(partner_id),--partner-id $(partner_id)) \
		$(if $(partner_channel_id),--partner-channel-id $(partner_channel_id)) \
		$(if $(template),--template $(template)) \
		$(if $(background),--background "$(background)") \
		$(if $(objective),--objective "$(objective)") \
		$(if $(initial_message),--initial-message "$(initial_message)") \
		$(if $(requester_name),--requester-name "$(requester_name)") \
		$(if $(requester_phone),--requester-phone "$(requester_phone)") \
		$(if $(max_turns),--max-turns $(max_turns)) \
		$(if $(temperature),--temperature $(temperature)) \
		$(if $(speed),--speed $(speed)) \
		$(if $(no_reset),--no-reset) \
		$(if $(no_save),--no-save) \
		$(if $(no_auto_create),--no-auto-create)


simulate-lkk:
	make simulate claim_id="68815eecccad8334e9757a70" template="bpc_pcd_complete_journey" max_turns=10

simulate-bpc-ineligible:
	make simulate claim_id="684307550dfad8c3d22f4414" template="bpc_loas_ineligible_retiree_journey" max_turns=10

simulate-bpc-pcd-complete:
	make simulate claim_id="684307550dfad8c3d22f4414" template="bpc_pcd_complete_journey" max_turns=30

# Shorthand for PCD simulation with new claim
simulate-pcd-new:
	make simulate partner_id="6880f438d8d97e41514d84c9" partner_channel_id="ofMlUkCH" template="bpc_loas_ineligible_retiree_journey" max_turns=10

# Examples:
# Basic simulation with existing claim and template:
# make simulate claim_id="68815eecccad8334e9757a70" template="bpc_loas_basic"
#
# Custom simulation with partner (auto-creates claim):
# make simulate partner_id="6880f438d8d97e41514d84c9" partner_channel_id="ofMlUkCH" \
#   background="Sou professor, 45 anos, dúvidas sobre aposentadoria" \
#   objective="Entender aposentadoria especial para educação" \
#   max_turns=10
#
# Quick airline dispute test:
# make simulate partner_id="6880f438d8d97e41514d84c9" partner_channel_id="ofMlUkCH" template="airline_dispute_quick"
#
# BPC ineligible retiree test:
# make simulate partner_id="6880f438d8d97e41514d84c9" partner_channel_id="ofMlUkCH" template="bpc_loas_ineligible_retiree_journey"
#
# BPC PCD complete journey:
# make simulate partner_id="6880f438d8d97e41514d84c9" partner_channel_id="ofMlUkCH" template="bpc_pcd_complete_journey"

claim-lkk-carreira:
	make claim claim_id="684307550dfad8c3d22f4414"

claim-lkk-concierge:
	make claim claim_id="68815eecccad8334e9757a70"

claim-ayk:
	make claim claim_id="5511982256236" stage="SCREENING" force_ai_mode=true

claim-rf:
	make claim claim_id="6841eb309dfcda591b9627bd"

claim-mp:
	make claim claim_id="686d7c90448367bdbe0f3913"

claim-thi:
	make claim claim_id="687fdc24dcdffb3ca0525592" agent_name="Knowledge Block Selector"

# Generate chat history file from a claim
# Usage: make generate-chat-history claim_id="your_claim_id"
# make generate-chat-history claim_id="683ef92d4f817201a41325b9"
generate-chat-history:
	@if [ -z "$(claim_id)" ]; then \
		echo "Error: claim_id is required. Usage: make generate-chat-history claim_id=\"your_claim_id\""; \
		exit 1; \
	fi; \
	poetry run python -c "from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.history import create_chat_history_from_claim, save_chat_history_to_file; \
	chat_history = create_chat_history_from_claim('$(claim_id)'); \
	file_path = save_chat_history_to_file(chat_history, '$(claim_id)'); \
	print(f'Chat history saved to: {file_path}')"

clean-branches:
	@echo "Cleaning branches (keeping main, staging, sandbox)"
	git branch | grep -v "main\|staging\|sandbox" | xargs -r git branch -D

# Usage:
#   make upload-document DOCUMENT_PATH=path/to/file.pdf PARTNER_ID=partner_id [SKIP_PROCESSING=true] [DEPLOYMENT_STAGE=staging|production]
#
# Required:
#   DOCUMENT_PATH: Path to the document file
#   PARTNER_ID: Partner ID from partner_configs.yml for the target environment
#
# Optional:
#   SKIP_PROCESSING: Set to true to skip document processing (recommended for videos)
#   DEPLOYMENT_STAGE: Target environment (staging or production, defaults to staging)
#
# Examples:
#   make upload-document DOCUMENT_PATH=data/sample.pdf PARTNER_ID=6821f90f219d6482dbad22f7
#   make upload-document DOCUMENT_PATH=data/video.mp4 PARTNER_ID=6821f90f219d6482dbad22f7 SKIP_PROCESSING=true DEPLOYMENT_STAGE=production
#
# Note: Credentials are automatically loaded from data/laas_documents_pipeline_credentials.json
# Consult lexter_copilot/services/partner_configs/partner_configs.yml for correct partner_ids

upload-document:
	@if [ -z "$(DOCUMENT_PATH)" ]; then \
		echo "Error: DOCUMENT_PATH is required. Usage: make upload-document DOCUMENT_PATH=path/to/file PARTNER_ID=partner_id"; \
		exit 1; \
	fi; \
	if [ -z "$(PARTNER_ID)" ]; then \
		echo "Error: PARTNER_ID is required. Consult lexter_copilot/services/partner_configs/partner_configs.yml for the correct partner_id"; \
		exit 1; \
	fi; \
	if [ ! -f "data/laas_documents_pipeline_credentials.json" ]; then \
		echo "Error: Credentials file not found: data/laas_documents_pipeline_credentials.json"; \
		echo "Please create this file as a JSON array with objects containing environment, url, and token fields"; \
		exit 1; \
	fi; \
	poetry run python lexter_copilot/scripts/upload_document.py $(DOCUMENT_PATH) \
		--partner_id $(PARTNER_ID) \
		$(if $(SKIP_PROCESSING),--skip_processing,) \
		$(if $(DEPLOYMENT_STAGE),--deployment_stage $(DEPLOYMENT_STAGE),)
