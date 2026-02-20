.PHONY: install dev run test lint docker-up docker-down benchmark clean

install:
	pip install -e .

dev:
	pip install -e ".[dev]"

run:
	python -m nexus

test:
	python -m pytest tests/ -v --tb=short

lint:
	ruff check nexus/ tests/
	black --check nexus/ tests/

format:
	black nexus/ tests/
	ruff check --fix nexus/ tests/

docker-up:
	docker compose up -d

docker-down:
	docker compose down

benchmark:
	python -m pytest tests/benchmarks/ -v --tb=short

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf build/ dist/ .pytest_cache/ htmlcov/ .coverage
