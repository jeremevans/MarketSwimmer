# Testing the MarketSwimmer repository

## Quick start

Run all tests from the project root:

```powershell
pytest -q
```

Or use the Makefile:

```powershell
make test
```

What tests we added

- `tests/test_prepare_input.py` — verifies `prepare_input_file` copies a matching XLSX (case-insensitive) into `streamlined/input`.
- `tests/test_plot_waterfall.py` — creates a small CSV and asserts `plot_owner_earnings_waterfall` writes a PNG.

Notes

- Tests are minimal smoke tests and touch the repository filesystem. For more robust tests, consider using `pytest` fixtures and `tmp_path` to isolate filesystem effects, and mocking for external IO.
- Next steps: convert `dev_scripts/` to pytest tests, add CI (GitHub Actions), and add linters and type checks.

## Additional helper: converter CLI

We added a small converter to help move data between CSV and XLSX formats during testing and development:

Convert CSV -> XLSX

```powershell
python -m streamlined.convert_io --csv-to-xlsx data/my.csv streamlined/output/my.xlsx
```

Convert XLSX -> CSV

```powershell
python -m streamlined.convert_io --xlsx-to-csv streamlined/output/my.xlsx data/my.csv
```

## Quick test run

Run the whole test suite from the repo root:

```powershell
pytest -q
```

## Legacy CLI compatibility

Historically some users invoked the CLI using single-dash flags, for example `marketswimmer -gui`.
Typer expects subcommands (`marketswimmer gui`). To make the tool forgiving, the CLI includes a
small compatibility shim that rewrites a few common legacy invocations:

- `-g` or `-gui` -> `gui`
- `-a` -> `analyze`
- `-s` -> `status`
- `-v` -> `version`

This is best-effort: the shim only rewrites when there is a single extra argument (to avoid
accidentally changing real flag usage). If you rely on exact flag parsing in scripts, use the
subcommand form (`marketswimmer gui`).

Or run an individual test file, for example:

```powershell
pytest tests/test_convert_io.py -q
```
