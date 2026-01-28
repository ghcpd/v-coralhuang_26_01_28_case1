# Snowflake UNNEST ➜ FLATTEN fix

## 🧩 Problem statement
Transpiling DuckDB `UNNEST` into Snowflake via `sqlglot` (or this dialect) incorrectly emitted `EXPLODE(...)`, which is **not valid Snowflake SQL**. Snowflake requires array expansion via `FLATTEN` table functions, e.g. `TABLE(FLATTEN(INPUT => ...))`. Consequently, `sg.parse_one("select unnest([1, 2, 3])", read="duckdb").sql(dialect="snowflake")` produced `SELECT EXPLODE([1, 2, 3])` (invalid) instead of a Snowflake-compatible `FLATTEN` form.

## 🛠️ Environment setup
- **Python**: 3.9+ (tested on 3.11)
- **Dependencies**: managed by `run_tests` (installs `sqlglot>=26.0.0`, `pytest>=7`)
- **OS**: Cross-platform (Windows-friendly, shebang-enabled for POSIX)

## 🐞 How to reproduce the bug (pre-fix)
> Note: This illustrates the **prior** behavior; current code is fixed.

```python
import sqlglot as sg
# Using DuckDB dialect as input
expr = sg.parse_one("select unnest([1, 2, 3])", read="duckdb")
print(expr.sql(dialect="snowflake"))
# ❌ Previously: SELECT EXPLODE(ARRAY(1, 2, 3))  (invalid in Snowflake)
```

## ✅ What the fix does
- Adds Snowflake-specific generation for `UNNEST` via `FLATTEN` table functions:
  - `SELECT value FROM TABLE(FLATTEN(INPUT => [1, 2, 3]))`
- Rewrites `EXPLODE`/`UNNEST` projections into `FROM`-based `FLATTEN` constructs for Snowflake validity.
- Ensures no `EXPLODE` token appears in Snowflake output.
- Provides regression tests covering projection, `FROM` usage, and aliasing.

## ▶️ Run the tests
```bash
./run_tests
```
This script will:
1. Install required Python packages (`sqlglot`, `pytest`).
2. Execute the pytest suite in `tests/`.

## 📈 Expected output (passing)
A successful run will resemble:
```
============================= test session starts =============================
collected 3 items

tests/test_snowflake_unnest.py ...                                       [100%]

============================== 3 passed in X.XXs ==============================
```

## 📦 Files added/changed
- `snowflake.py`: Snowflake dialect generator updates (`UNNEST` ➜ `FLATTEN`, simple explode-to-unnest rewrite, `unnest_sql`).
- `snowflake_helpers.py`: Compatibility helpers, `explode_projection_to_unnest_simple`, export underscore-prefixed helpers.
- `tests/test_snowflake_unnest.py`: Regression tests.
- `run_tests`: One-command test runner.
- `README.md`: This document.

## ⚠️ Notes / Limitations
- The provided rewrite focuses on syntactic correctness and common `UNNEST`/`EXPLODE` usage. Advanced `POSEXPLODE`/outer explode semantics are not covered here.
- If using a different `sqlglot` version, helper compatibility shims are included (`format_time_lambda`, `ts_or_ds_to_date_sql`).
