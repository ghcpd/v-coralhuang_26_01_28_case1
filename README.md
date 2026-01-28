# Snowflake UNNEST -> FLATTEN Fix

## 🧩 Problem Statement
Transpiling DuckDB `UNNEST` to Snowflake was emitting `EXPLODE(...)`, which is not valid Snowflake SQL. Snowflake requires array expansion via `FLATTEN` table functions (e.g., `TABLE(FLATTEN(INPUT => ...))`). This change adds Snowflake-specific handling for `exp.Unnest` so generated SQL is syntactically valid and semantically aligned with Snowflake.

## 🛠️ Environment Setup
- **Python**: 3.8+
- **Dependencies**: `sqlglot`, `pytest`

Dependencies are installed automatically by the provided `run_tests` script (uses `pip`). If you prefer manual installation:

```bash
python -m pip install -U sqlglot pytest
```

## 🐞 How to Reproduce the Bug (Pre-fix)
Run the following before applying the fix:

```python
import sqlglot as sg
sg.parse_one("select unnest([1, 2, 3])", read="duckdb").sql(dialect="snowflake")
# ➜ "SELECT EXPLODE([1, 2, 3])"  (INVALID in Snowflake)
```

## ✅ What the Fix Does
- Adds Snowflake generator support for `exp.Unnest` -> `TABLE(FLATTEN(INPUT => ...))`.
- Rewrites projection-only `UNNEST` (e.g., `SELECT UNNEST([1,2,3])`) into a Snowflake-valid form: `SELECT VALUE FROM TABLE(FLATTEN(INPUT => [1, 2, 3]))`.
- Adds regression tests to guard against reintroducing `EXPLODE` for Snowflake.

## 🚀 Running Tests
Use the one-command test runner from repo root:

```bash
./run_tests
```

> On Windows PowerShell, use: `python .\run_tests` or `./run_tests` if execution policy allows. The script installs `sqlglot` and `pytest` if missing, runs the suite, and exits non-zero on failure.

Expected passing output (abridged):

```
============================= test session starts =============================
collected 3 items

tests/test_snowflake_unnest.py ...                                     [100%]

============================== 3 passed in X.XXs ==============================
```

> Note: The generated Snowflake SQL for `UNNEST` may include additional helper
> constructs (e.g., positional joins) produced by upstream rewrites, but it must
> **always** emit `FLATTEN` and never `EXPLODE`.

## 📌 Notes & Limitations
- **Multi-arg `UNNEST(a, b, ...)`** is not yet supported in this minimal fix; a `NotImplementedError` is raised. Snowflake's `FLATTEN` accepts a single input. Extend with struct/array packaging if needed.
- When used in `FROM`/`JOIN` contexts, `UNNEST` is rendered as `TABLE(FLATTEN(INPUT => ...))`, which is acceptable in Snowflake. Projection-only rewriting currently supports the simple pattern `SELECT UNNEST(<single_expr>) [AS alias]` with no existing `FROM` clause.
- Flatten returns a `VALUE` column (Snowflake standard). Aliases on `UNNEST` projections are preserved by aliasing `VALUE`.

## 📄 Files Changed
- `snowflake_helpers.py`: Added `_get_unnest_args`, `_unnest_to_flatten_sql`, and `_rewrite_select_unnest_for_snowflake` helpers.
- `snowflake.py`: Wired Snowflake `Generator` to emit `FLATTEN` for `exp.Unnest` and added a minimal `SELECT` rewrite for projection-only `UNNEST`.
- `tests/test_snowflake_unnest.py`: Regression tests.
- `run_tests`: One-command test runner.
