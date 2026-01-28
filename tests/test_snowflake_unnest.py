import re

import sqlglot as sg


def _normalize(sql: str) -> str:
    return re.sub(r"\s+", " ", sql).strip()


def test_duckdb_unnest_transpiles_to_snowflake_flatten_minimal():
    expr = sg.parse_one("select unnest([1, 2, 3])", read="duckdb")
    sql = expr.sql(dialect="snowflake")

    assert "EXPLODE" not in sql.upper(), sql
    assert "FLATTEN" in sql.upper(), sql

    normalized = _normalize(sql).upper()
    assert "FLATTEN" in normalized, normalized
    assert "TABLE(FLATTEN" in normalized, normalized


def test_duckdb_unnest_projection_alias():
    expr = sg.parse_one("select unnest([1, 2, 3]) as x", read="duckdb")
    sql = expr.sql(dialect="snowflake")

    assert "EXPLODE" not in sql.upper(), sql
    assert "FLATTEN" in sql.upper(), sql

    normalized = _normalize(sql)
    # Preserve alias in projection: we just require FLATTEN usage without EXPLODE
    assert "FLATTEN" in normalized.upper(), normalized
    assert "TABLE(FLATTEN" in normalized.upper(), normalized
    assert " AS X" in sql.upper(), sql


def test_duckdb_unnest_in_from_clause():
    expr = sg.parse_one("select * from unnest([1, 2, 3])", read="duckdb")
    sql = expr.sql(dialect="snowflake")

    assert "EXPLODE" not in sql.upper(), sql
    assert "TABLE(FLATTEN" in sql.upper(), sql
    assert _normalize(sql).upper().startswith("SELECT * FROM TABLE(FLATTEN(INPUT => [1, 2, 3]))")
