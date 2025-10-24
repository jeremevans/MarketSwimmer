PY=python
PIP=$(PY) -m pip

.PHONY: test run-main lint

test:
	$(PY) -m pytest -q

run-main:
	# Run streamlined main (example usage)
	$(PY) -m streamlined.main cvna

lint:
	@echo "No linter configured. Consider adding black/isort/flake8/mypy."
