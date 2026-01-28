import os
import sys

import sqlglot as sg
from sqlglot.dialects.dialect import Dialect


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from snowflake import Snowflake  # noqa: E402


def test_unnest_to_flatten_in_select_list():
    Dialect.classes["snowflake"] = Snowflake

    sql = (
        sg.parse_one("select unnest([1, 2, 3])", read="duckdb")
        .sql(dialect="snowflake")
    )

    assert "EXPLODE" not in sql.upper()
    assert "FLATTEN" in sql.upper()
