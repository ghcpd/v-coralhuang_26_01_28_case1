# Snowflake UNNEST → FLATTEN Fix

## Problem
Transpiling DuckDB `UNNEST` to Snowflake emitted invalid SQL (`EXPLODE`). Snowflake requires `FLATTEN` table functions (e.g., `TABLE(FLATTEN(INPUT => ...))`). This patch adds Snowflake-specific handling so `UNNEST`/`EXPLODE` generates Snowflake-valid SQL.

## Environment Setup
- Python 3.11 (recommended)
- Create virtualenv (optional): `python -m venv .venv`
- Activate and install deps: `python -m pip install -r requirements.txt`

## Reproduce (pre-fix)
```python
import sqlglot as sg
sg.parse_one("select unnest([1, 2, 3])", read="duckdb").sql(dialect="snowflake")
# Previously: SELECT EXPLODE([1, 2, 3])  (invalid in Snowflake)
```

## Run Tests
```bash
./run_tests       # POSIX
# or on Windows
./run_tests.cmd   # PowerShell / CMD
# or explicitly
python -m pytest -q
```

## Expected Output
Tests should pass and confirm Snowflake output uses `FLATTEN`:
- `select unnest([1, 2, 3])` → `SELECT VALUE FROM TABLE(FLATTEN(INPUT => [1, 2, 3]))`
- Aliasing and `FROM UNNEST` contexts also use `TABLE(FLATTEN(...))`

When running `./run_tests`, expect a zero exit code and pytest summary `3 passed`.
