import sqlglot as sg

import snowflake  # noqa: F401


def test_duckdb_unnest_select_list_rewrites_to_flatten():
    sql = sg.parse_one("select unnest([1, 2, 3])", read="duckdb").sql(dialect="snowflake")
    upper = sql.upper()

    assert "EXPLODE" not in upper
    assert "FLATTEN" in upper
    assert "TABLE(" in upper
    assert "SELECT" in upper and "FROM" in upper


def test_duckdb_unnest_from_clause_generates_flatten_table():
    sql = sg.parse_one("select * from unnest([1, 2, 3])", read="duckdb").sql(dialect="snowflake")
    upper = sql.upper()

    assert "EXPLODE" not in upper
    assert "UNNEST" not in upper
    assert "FLATTEN" in upper
    assert "TABLE(" in upper
