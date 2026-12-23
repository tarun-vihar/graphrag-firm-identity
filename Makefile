.PHONY: install run test lint format seed

install:
	python -m pip install -e '.[dev]'

run:
	uvicorn app.main:app --reload

test:
	pytest -q

lint:
	ruff check . && mypy app

format:
	ruff format .

seed:
	python -m app.seed
