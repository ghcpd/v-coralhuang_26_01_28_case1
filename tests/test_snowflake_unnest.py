import sqlglot as sg

import snowflake as sf


def transpile(sql: str, read: str = "duckdb") -> str:
    return sg.parse_one(sql, read=read).sql(dialect=sf.Snowflake)


def test_minimal_projection_unnest_is_flatten_table():
    sql = transpile("select unnest([1, 2, 3])")
    assert "EXPLODE" not in sql.upper(), sql
    assert "FLATTEN" in sql.upper(), sql
    assert sql == "SELECT value FROM TABLE(FLATTEN(INPUT => [1, 2, 3])) AS _u(seq, key, path, index, value, this)"


def test_from_unnest_generates_flatten_table():
    sql = transpile("select * from unnest([1, 2])")
    assert "EXPLODE" not in sql.upper(), sql
    assert sql == "SELECT * FROM TABLE(FLATTEN(INPUT => [1, 2])) AS _u(seq, key, path, index, value, this)"


def test_projection_alias_preserved_for_unnest():
    sql = transpile("select unnest([1, 2]) as v")
    assert "EXPLODE" not in sql.upper(), sql
    assert sql == "SELECT value AS v FROM TABLE(FLATTEN(INPUT => [1, 2])) AS _u(seq, key, path, index, value, this)"
