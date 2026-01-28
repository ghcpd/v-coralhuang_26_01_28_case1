# DuckDB `UNNEST` → Snowflake `FLATTEN` (Regression Fix)

When transpiling SQL from DuckDB to Snowflake, `UNNEST(...)` could be emitted as `EXPLODE(...)`, which is **not valid Snowflake SQL**. Snowflake expands arrays via the `FLATTEN` table function (typically via `TABLE(FLATTEN(INPUT => ...))`).

This repo contains a dialect-level fix that rewrites/prints DuckDB `UNNEST`/`EXPLODE` into Snowflake-compatible `FLATTEN` constructs.

## Using the patched dialect in this repo

This repo provides a local module [snowflake.py](snowflake.py) that patches sqlglot's in-memory dialect registry so that `dialect="snowflake"` uses the patched behavior:

```python
import snowflake  # patches sqlglot's dialect registry
import sqlglot as sg

print(sg.parse_one("select unnest([1, 2, 3])", read="duckdb").sql(dialect="snowflake"))
```

## Setup

- Python: 3.11+ recommended
- Dependencies:
  - `sqlglot`
  - `pytest`

If you don’t already have them:

```bash
python -m pip install -U sqlglot pytest
```

## Reproduce the original bug (pre-fix)

Minimal example that used to yield invalid Snowflake SQL:

```python
import sqlglot as sg
sg.parse_one("select unnest([1, 2, 3])", read="duckdb").sql(dialect="snowflake")
```

The problematic output shape was:

```sql
SELECT EXPLODE([1, 2, 3])
```

## What the fix does

For simple projections like:

```sql
SELECT UNNEST([1, 2, 3])
```

the Snowflake dialect rewrite produces a Snowflake-valid form:

```sql
SELECT value FROM TABLE(FLATTEN(INPUT => [1, 2, 3]))
```

Notes / limitations:
- The rewrite is intentionally conservative and currently targets the common invalid case where `UNNEST`/`EXPLODE` appears as the only projection and there is no `FROM` clause.
- For `UNNEST` used as a table source (`FROM UNNEST(...)`), the generator emits `TABLE(FLATTEN(INPUT => ...))`.

## Running tests

Use the one-command runner:

```bash
./run_tests
```

On Windows PowerShell, if executing `./run_tests` directly is not supported, run:

```bash
python ./run_tests
```

Passing looks like:
- Exit code `0`
- Pytest reports all tests passed
