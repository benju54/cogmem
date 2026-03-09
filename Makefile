UV ?= uv

.PHONY: install lint typecheck test test-integration run build

install:
	$(UV) sync --all-extras --dev

lint:
	$(UV) run ruff check .
	$(UV) run ruff format --check .

typecheck:
	$(UV) run mypy src tests

test:
	$(UV) run pytest --cov=agent_memory_hub --cov-report=term-missing

test-integration:
	$(UV) run pytest -m integration

run:
	$(UV) run amh --help

build:
	$(UV) build

