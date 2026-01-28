import sqlglot
from sqlglot.dialects.dialect import Dialect
from snowflake import Snowflake

# Ensure our local Snowflake dialect is used
Dialect._classes["snowflake"] = Snowflake

def to_snowflake(sql: str, read: str = "duckdb") -> str:
    return sqlglot.parse_one(sql, read=read).sql(dialect="snowflake")


def test_duckdb_unnest_transpiles_to_flatten():
    out = to_snowflake("select unnest([1, 2, 3])")
    assert "EXPLODE" not in out.upper()
    assert "FLATTEN" in out.upper()
    assert out.strip() == "SELECT VALUE FROM TABLE(FLATTEN(INPUT => [1, 2, 3]))"


def test_duckdb_unnest_alias():
    out = to_snowflake("select unnest([1, 2]) as x")
    assert "VALUE AS X" in out.upper()
    assert out.strip() == "SELECT VALUE AS x FROM TABLE(FLATTEN(INPUT => [1, 2]))"


def test_duckdb_unnest_in_from():
    out = to_snowflake("select * from unnest([1, 2, 3])")
    assert out.strip() == "SELECT * FROM TABLE(FLATTEN(INPUT => [1, 2, 3]))"
