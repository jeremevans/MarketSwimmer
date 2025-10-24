Repository review and recommendations
====================================

Overview
--------
This repository contains two main flows: a full-featured `marketswimmer` package and a lighter `streamlined` set of scripts. The streamlined folder provides a simpler, script-based workflow. Both are useful, but they overlap in responsibilities.

Key findings
------------
- No formal test suite originally; several `dev_scripts/` provide ad-hoc checks.
- Tests added (minimal smoke tests) under `tests/` to validate basic I/O and plotting.
- `streamlined` scripts sometimes duplicate logic from `marketswimmer/core`.
- Some scripts use relative imports that require running as packages; standardized absolute imports were applied to `streamlined/main.py`.
- File discovery logic (downloaded files vs input) was brittle; made case-insensitive and more tolerant and added debug output.

Prioritized recommendations (short term)
-------------------------------------
1. Keep `streamlined` as a thin orchestration layer that calls reusable functions in `marketswimmer/core` (avoid duplicated logic).
2. Add pytest tests for core functions (owner earnings calculation, NWC logic) using fixtures and mocking for file I/O.
3. Add CI (GitHub Actions) to run tests on push and PRs.
4. Standardize imports and packaging: ensure modules use package-style imports so `python -m` works uniformly.
5. Add a requirements file or pin dependencies in `pyproject.toml`/`requirements.txt` for reproducible environments.

Prioritized recommendations (longer term)
--------------------------------------
- Introduce static analysis (black, isort, flake8, mypy) with pre-commit hooks.
- Convert ad-hoc `dev_scripts/` to automated tests.
- Replace filesystem side-effects in tests with `tmp_path` fixtures and mocking.
- Add comprehensive end-to-end tests (small sample XLSX files stored in `tests/data/`).

Next steps I can implement
-------------------------
1. Convert 2-3 `dev_scripts/` to pytest tests with fixtures.
2. Add GitHub Actions workflow to run `pytest`.
3. Add `requirements.txt` or update `pyproject.toml` with test extras.
