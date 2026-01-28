# Snowflake UNNEST → FLATTEN Fix

## Problem statement
DuckDB `UNNEST` expressions were transpiled to `EXPLODE(...)` when targeting the Snowflake dialect, which is not valid Snowflake SQL. Snowflake requires array expansion via `FLATTEN`-based table functions, so the generated SQL was syntactically invalid.

## Environment setup
- Python 3.11+
- Dependencies: `sqlglot`, `pytest`

Install dependencies:

```bash
pip install -r requirements.txt
```

## How to reproduce the bug (pre-fix)
Before the fix, the following produced invalid Snowflake SQL containing `EXPLODE`:

```python
import sqlglot as sg
sg.parse_one("select unnest([1, 2, 3])", read="duckdb").sql(dialect="snowflake")
```

## How to run tests
Use the provided one-command runner:

```bash
./run_tests
```

On Windows PowerShell, use:

```bash
./run_tests.cmd
```

## Expected output / passing criteria
- Tests complete successfully with exit code 0.
- The Snowflake SQL output for `select unnest([1, 2, 3])` contains `FLATTEN` and does not contain `EXPLODE`.

## Notes / limitations
- The Snowflake generator emits `TABLE(FLATTEN(INPUT => ...))` for `UNNEST` and rewrites the simple `SELECT UNNEST(...)` case into `SELECT value FROM TABLE(FLATTEN(...))` to maintain Snowflake-valid SQL.
- More complex `UNNEST` usage patterns should continue to produce valid Snowflake syntax, but semantics outside the covered patterns may require additional dialect-aware rewriting.
