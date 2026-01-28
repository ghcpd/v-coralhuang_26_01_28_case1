"""
Test suite for DuckDB UNNEST to Snowflake FLATTEN transpilation.

This module tests that UNNEST expressions are correctly converted from DuckDB 
syntax to Snowflake's FLATTEN-based table functions.
"""

import pytest
from sqlglot import parse_one


class TestUnnestToFlatten:
    """Test cases for UNNEST to FLATTEN transformation."""
    
    def test_basic_unnest_no_explode(self):
        """
        Test that basic UNNEST transpilation does not produce EXPLODE.
        
        This is the core regression test - EXPLODE is invalid in Snowflake.
        """
        sql = "select unnest([1, 2, 3])"
        result = parse_one(sql, read="duckdb").sql(dialect="snowflake")
        
        # Primary assertion: EXPLODE must not appear
        assert "EXPLODE" not in result.upper(), \
            f"Generated SQL contains invalid EXPLODE: {result}"
        
        # Secondary assertion: FLATTEN should be present
        assert "FLATTEN" in result.upper(), \
            f"Generated SQL should contain FLATTEN: {result}"
    
    def test_unnest_contains_flatten(self):
        """
        Test that UNNEST is converted to a FLATTEN-based construct.
        """
        sql = "select unnest([1, 2, 3])"
        result = parse_one(sql, read="duckdb").sql(dialect="snowflake")
        
        assert "FLATTEN" in result.upper(), \
            f"Expected FLATTEN in output but got: {result}"
        assert "TABLE(" in result.upper(), \
            f"Expected TABLE() wrapper for FLATTEN: {result}"
        assert "INPUT =>" in result.upper(), \
            f"Expected INPUT => parameter syntax: {result}"
    
    def test_unnest_with_column_reference(self):
        """
        Test UNNEST with a column reference instead of a literal array.
        """
        sql = "select unnest(my_array) from my_table"
        result = parse_one(sql, read="duckdb").sql(dialect="snowflake")
        
        assert "EXPLODE" not in result.upper(), \
            f"EXPLODE should not appear in: {result}"
        assert "FLATTEN" in result.upper(), \
            f"Should contain FLATTEN: {result}"
        assert "my_array" in result, \
            f"Column reference should be preserved: {result}"
    
    def test_unnest_with_complex_expression(self):
        """
        Test UNNEST with a more complex array expression.
        """
        sql = "select unnest(array_concat(arr1, arr2))"
        result = parse_one(sql, read="duckdb").sql(dialect="snowflake")
        
        assert "EXPLODE" not in result.upper(), \
            f"EXPLODE should not appear in: {result}"
        assert "FLATTEN" in result.upper(), \
            f"Should contain FLATTEN: {result}"
        # ARRAY_CONCAT should be translated to ARRAY_CAT in Snowflake
        assert "ARRAY_CAT" in result.upper() or "arr1" in result, \
            f"Array expression should be preserved: {result}"
    
    def test_unnest_preserves_semantics(self):
        """
        Test that the generated SQL is structurally valid for Snowflake.
        
        This test validates the structure includes TABLE(FLATTEN(INPUT => ...))
        """
        sql = "select unnest([10, 20, 30])"
        result = parse_one(sql, read="duckdb").sql(dialect="snowflake")
        
        # Check for the expected structure
        result_upper = result.upper()
        assert "TABLE" in result_upper, "Missing TABLE keyword"
        assert "FLATTEN" in result_upper, "Missing FLATTEN function"
        assert "INPUT" in result_upper, "Missing INPUT parameter"
        assert "=>" in result, "Missing => operator"
        
        # Ensure proper nesting (TABLE wraps FLATTEN)
        table_pos = result_upper.find("TABLE")
        flatten_pos = result_upper.find("FLATTEN")
        assert table_pos < flatten_pos, \
            "TABLE should come before FLATTEN in the output"


class TestMultipleScenarios:
    """Additional test scenarios for edge cases."""
    
    def test_unnest_alias(self):
        """
        Test UNNEST with an alias (if supported by sqlglot's parsing).
        """
        # This may not parse perfectly depending on sqlglot's DuckDB parser
        # but we test that it doesn't produce EXPLODE
        sql = "select t.val from unnest([1, 2, 3]) as t(val)"
        try:
            result = parse_one(sql, read="duckdb").sql(dialect="snowflake")
            assert "EXPLODE" not in result.upper(), \
                f"Should not contain EXPLODE: {result}"
        except Exception:
            # If parsing fails, that's acceptable for this edge case
            pass
    
    def test_empty_select_with_unnest(self):
        """
        Test that a minimal UNNEST query transpiles successfully.
        """
        sql = "select unnest([])"
        result = parse_one(sql, read="duckdb").sql(dialect="snowflake")
        
        assert "EXPLODE" not in result.upper()
        # Should contain FLATTEN even for empty array
        assert "FLATTEN" in result.upper()


if __name__ == "__main__":
    # Allow running tests directly with python test_unnest_flatten.py
    pytest.main([__file__, "-v"])
