PYTHON ?= python3

.PHONY: setup etl static-data test test-js run lint

setup:
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt
	pre-commit install

etl:
	$(PYTHON) -m src.etl --strict

static-data:
	$(PYTHON) scripts/build_static_data.py

test:
	pytest -q

test-js:
	node --check app.js
	node --check data.js
	node --test tests/test_app_js.mjs

run:
	streamlit run app/Home.py

lint:
	ruff check .
