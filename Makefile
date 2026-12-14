# Shortcuts to run the project from scratch.
PYTHON ?= python3

.PHONY: install clean-data charts readme test lint all

# Install runtime and development dependencies.
install:
	$(PYTHON) -m pip install -r requirements-dev.txt

# Clean the raw CSV (pandas and pure-Python pipelines).
clean-data:
	$(PYTHON) scripts/pandas_pipeline.py
	$(PYTHON) scripts/main.py

# Regenerate every chart in visualizations/.
charts:
	$(PYTHON) scripts/eda_visualizations.py

# Recompute the statistics and rebuild README.md.
readme:
	$(PYTHON) scripts/generate_readme.py

test:
	$(PYTHON) -m pytest -v

lint:
	$(PYTHON) -m ruff check scripts tests

# Full pipeline: clean -> charts -> README -> lint -> tests.
all:
	$(PYTHON) scripts/run_all.py
	$(MAKE) lint test
