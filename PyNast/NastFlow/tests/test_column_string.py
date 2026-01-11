# PyNast/NastFlow/tests/test_column_string.py
from __future__ import annotations
import pytest
import pandas as pd
from ..operations.column_string import ColumnStrMethodAccessor, ColumnNameStringHandler

@pytest.fixture
def sample_df() -> pd.DataFrame:
    """Provides a sample DataFrame for testing."""
    return pd.DataFrame({
        "col_A": [1, 2],
        "col_B": [3, 4],
        "  bad_format_C  ": [5, 6],
        "sales_2023": [7, 8],
        "temp_D": [9, 10]
    })

class TestColumnStrMethodAccessor:
    """
    Unit and integration tests for the ColumnStrMethodAccessor, ensuring it
    correctly applies string operations based on the declarative selector DSL.
    """
    
    ALLOWED_OPS = {
        "lower", "upper", "strip", "replace", "capitalize"
    }

    def test_initialization(self, sample_df: pd.DataFrame):
        """Tests that the accessor initializes its state correctly."""
        print(f"\n--- test_initialization ---")
        print(f"Initial DataFrame Columns: {sample_df.columns.tolist()}")
        accessor = ColumnStrMethodAccessor(sample_df, allowed_ops=self.ALLOWED_OPS)
        print(f"Accessor initial_columns: {accessor._initial_columns.tolist()}")
        print(f"Accessor current_columns after init: {accessor._current_columns.tolist()}")
        assert accessor._initial_columns.equals(sample_df.columns)
        assert accessor._current_columns.equals(sample_df.columns)
        assert accessor._factory is not None

    def test_single_op_all_columns(self, sample_df: pd.DataFrame):
        """Tests applying a single operation (upper) to all columns."""
        print(f"\n--- test_single_op_all_columns ---")
        accessor = ColumnStrMethodAccessor(sample_df, allowed_ops=self.ALLOWED_OPS)
        print(f"Initial current_columns: {accessor._current_columns.tolist()}")
        
        op_group = {
            "select": {"type": "regex_contains", "pattern": ".*"},
            "apply": [{"op": "upper"}]
        }
        print(f"Applying operation group: {op_group}")
        accessor.apply_group_operations(op_group)
        print(f"current_columns after operation: {accessor._current_columns.tolist()}")
        result_df = accessor.to_df()
        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        
        expected_columns = pd.Index([
            "COL_A", "COL_B", "  BAD_FORMAT_C  ", "SALES_2023", "TEMP_D"
        ])
        assert result_df.columns.equals(expected_columns)

    def test_single_op_by_name(self, sample_df: pd.DataFrame):
        """Tests applying strip to a single column selected by its name."""
        print(f"\n--- test_single_op_by_name ---")
        accessor = ColumnStrMethodAccessor(sample_df, allowed_ops=self.ALLOWED_OPS)
        print(f"Initial current_columns: {accessor._current_columns.tolist()}")
        
        op_group = {
            "select": {"type": "name", "value": "  bad_format_C  "},
            "apply": [{"op": "strip"}]
        }
        print(f"Applying operation group: {op_group}")
        accessor.apply_group_operations(op_group)
        print(f"current_columns after operation: {accessor._current_columns.tolist()}")
        result_df = accessor.to_df()
        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        
        expected_columns = pd.Index([
            "col_A", "col_B", "bad_format_C", "sales_2023", "temp_D"
        ])
        assert result_df.columns.equals(expected_columns)

    def test_chain_on_single_selection(self, sample_df: pd.DataFrame):
        """Tests chaining multiple ops (strip, then lower) on one selection."""
        print(f"\n--- test_chain_on_single_selection ---")
        accessor = ColumnStrMethodAccessor(sample_df, allowed_ops=self.ALLOWED_OPS)
        print(f"Initial current_columns: {accessor._current_columns.tolist()}")
        
        op_group = {
            "select": {"type": "name", "value": "  bad_format_C  "},
            "apply": [
                {"op": "strip"},
                {"op": "lower"}
            ]
        }
        print(f"Applying operation group: {op_group}")
        accessor.apply_group_operations(op_group)
        print(f"current_columns after operation: {accessor._current_columns.tolist()}")
        result_df = accessor.to_df()
        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        
        expected_columns = pd.Index([
            "col_A", "col_B", "bad_format_c", "sales_2023", "temp_D"
        ])
        assert result_df.columns.equals(expected_columns)
        
    def test_multiple_disjoint_operation_groups(self, sample_df: pd.DataFrame):
        """Tests two separate operation groups on different columns."""
        print(f"\n--- test_multiple_disjoint_operation_groups ---")
        accessor = ColumnStrMethodAccessor(sample_df, allowed_ops=self.ALLOWED_OPS)
        print(f"Initial current_columns: {accessor._current_columns.tolist()}")
        
        # Group 1: Uppercase col_A
        group_1 = {
            "select": {"type": "name", "value": "col_A"},
            "apply": [{"op": "upper"}]
        }
        print(f"Applying Group 1: {group_1}")
        accessor.apply_group_operations(group_1)
        print(f"current_columns after Group 1: {accessor._current_columns.tolist()}")

        # Group 2: Strip the badly formatted column
        group_2 = {
            "select": {"type": "name", "value": "  bad_format_C  "},
            "apply": [{"op": "strip"}]
        }
        print(f"Applying Group 2: {group_2}")
        accessor.apply_group_operations(group_2)
        print(f"current_columns after Group 2: {accessor._current_columns.tolist()}")
        
        result_df = accessor.to_df()
        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        
        expected_columns = pd.Index([
            "COL_A", "col_B", "bad_format_C", "sales_2023", "temp_D"
        ])
        assert result_df.columns.equals(expected_columns)

    def test_state_mutation_across_groups(self, sample_df: pd.DataFrame):
        """
        Tests that a later group can select columns based on the transformed
        names from an earlier group.
        """
        print(f"\n--- test_state_mutation_across_groups ---")
        accessor = ColumnStrMethodAccessor(sample_df, allowed_ops=self.ALLOWED_OPS)
        print(f"Initial current_columns: {accessor._current_columns.tolist()}")
        
        # Group 1: Strip the badly formatted column name
        group_1 = {
            "select": {"type": "name", "value": "  bad_format_C  "},
            "apply": [{"op": "strip"}]
        }
        print(f"Applying Group 1: {group_1}")
        accessor.apply_group_operations(group_1)
        print(f"current_columns after Group 1: {accessor._current_columns.tolist()}")

        # Group 2: Select the *newly stripped* column name and uppercase it
        group_2 = {
            "select": {"type": "name", "value": "bad_format_C"},
            "apply": [{"op": "upper"}]
        }
        
        accessor.apply_group_operations(group_1)
        # At this point, _current_columns should contain 'bad_format_C'
        print(f"Applying Group 2: {group_2}")
        accessor.apply_group_operations(group_2)
        print(f"current_columns after Group 2: {accessor._current_columns.tolist()}")
        
        result_df = accessor.to_df()
        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        
        expected_columns = pd.Index([
            "col_A", "col_B", "BAD_FORMAT_C", "sales_2023", "temp_D"
        ])
        assert result_df.columns.equals(expected_columns)

    def test_complex_dsl_selector(self, sample_df: pd.DataFrame):
        """Tests applying an op to columns selected via a complex 'or' combinator."""
        print(f"\n--- test_complex_dsl_selector ---")
        accessor = ColumnStrMethodAccessor(sample_df, allowed_ops=self.ALLOWED_OPS)
        print(f"Initial current_columns: {accessor._current_columns.tolist()}")
        
        op_group = {
            "select": {
                "type": "or",
                "selectors": [
                    {"type": "starts_with", "value": "col"},
                    {"type": "starts_with", "value": "sales"}
                ]
            },
            "apply": [{"op": "capitalize"}]
        }
        print(f"Applying operation group: {op_group}")
        accessor.apply_group_operations(op_group)
        print(f"current_columns after operation: {accessor._current_columns.tolist()}")
        result_df = accessor.to_df()
        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        
        expected_columns = pd.Index([
            "Col_a", "Col_b", "  bad_format_C  ", "Sales_2023", "temp_D"
        ])
        assert result_df.columns.equals(expected_columns)

    def test_error_on_disallowed_op(self, sample_df: pd.DataFrame):
        """Ensures a ValueError is raised for an operation not in allowed_ops."""
        print(f"\n--- test_error_on_disallowed_op ---")
        accessor = ColumnStrMethodAccessor(sample_df, allowed_ops={"upper"}) # Only allow 'upper'
        print(f"Initial current_columns: {accessor._current_columns.tolist()}")
        
        op_group = {
            "select": {"type": "name", "value": "col_A"},
            "apply": [{"op": "lower"}] # 'lower' is not allowed
        }
        print(f"Applying operation group (expecting error): {op_group}")
        with pytest.raises(ValueError, match="Operation 'lower' is not allowed by this handler"):
            accessor.apply_group_operations(op_group)

class TestColumnNameStringHandler:
    """
    Tests for the ColumnNameStringHandler class, ensuring its `execute` method
    properly orchestrates column name transformations and handles errors.
    """

    def test_execute_success_single_op(self, sample_df: pd.DataFrame):
        """
        Tests successful execution of a single operation group through the handler.
        """
        print(f"\n--- test_execute_success_single_op ---")
        print(f"Initial DataFrame Columns: {sample_df.columns.tolist()}")
        handler = ColumnNameStringHandler()
        params = {
            "operations": [
                {
                    "select": {"type": "regex_contains", "pattern": ".*"},
                    "apply": [{"op": "upper"}]
                }
            ]
        }
        print(f"Executing handler with operations: {params['operations']}")
        result_df = handler.execute(dataframe=sample_df, method="chain", params=params)
        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")

        expected_columns = pd.Index([
            "COL_A", "COL_B", "  BAD_FORMAT_C  ", "SALES_2023", "TEMP_D"
        ])
        assert result_df.columns.equals(expected_columns)
    
    def test_execute_success_multi_group_ops(self, sample_df: pd.DataFrame):
        """
        Tests successful execution with multiple operation groups, verifying
        state mutation across groups.
        """
        print(f"\n--- test_execute_success_multi_group_ops ---")
        print(f"Initial DataFrame Columns: {sample_df.columns.tolist()}")
        handler = ColumnNameStringHandler()
        params = {
            "operations": [
                # Group 1: Strip the badly formatted column name
                {
                    "select": {"type": "name", "value": "  bad_format_C  "},
                    "apply": [{"op": "strip"}]
                },
                # Group 2: Select the *newly stripped* column name and uppercase it
                {
                    "select": {"type": "name", "value": "bad_format_C"},
                    "apply": [{"op": "upper"}]
                }
            ]
        }
        print(f"Executing handler with operations: {params['operations']}")
        result_df = handler.execute(dataframe=sample_df, method="chain", params=params)
        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")

        expected_columns = pd.Index([
            "col_A", "col_B", "BAD_FORMAT_C", "sales_2023", "temp_D"
        ])
        assert result_df.columns.equals(expected_columns)

    def test_execute_invalid_dataframe_input(self):
        """Ensures ValueError is raised if dataframe is None."""
        print(f"\n--- test_execute_invalid_dataframe_input ---")
        handler = ColumnNameStringHandler()
        params = {"operations": []} # Operations list can be empty for this test
        print(f"Attempting to execute with dataframe=None (expecting error).")
        with pytest.raises(ValueError, match="ColumnNameStringHandler requires an input DataFrame."):
            handler.execute(dataframe=None, method="chain", params=params)

    def test_execute_invalid_method(self, sample_df: pd.DataFrame):
        """Ensures ValueError is raised for unsupported method."""
        print(f"\n--- test_execute_invalid_method ---")
        handler = ColumnNameStringHandler()
        params = {"operations": []}
        print(f"Attempting to execute with method='unsupported' (expecting error).")
        with pytest.raises(ValueError, match="ColumnNameStringHandler only supports the 'chain' method, not 'unsupported'."):
            handler.execute(dataframe=sample_df, method="unsupported", params=params)

    def test_execute_missing_operations_param(self, sample_df: pd.DataFrame):
        """Ensures TypeError is raised if 'operations' key is missing from params."""
        print(f"\n--- test_execute_missing_operations_param ---")
        handler = ColumnNameStringHandler()
        params = {} # Missing 'operations' key
        print(f"Attempting to execute with missing 'operations' key (expecting error).")
        with pytest.raises(TypeError, match="The 'chain' method requires a list of 'operations' in its parameters."):
            handler.execute(dataframe=sample_df, method="chain", params=params)

    def test_execute_operations_not_list(self, sample_df: pd.DataFrame):
        """Ensures TypeError is raised if 'operations' is not a list."""
        print(f"\n--- test_execute_operations_not_list ---")
        handler = ColumnNameStringHandler()
        params = {"operations": "not a list"}
        print(f"Attempting to execute with 'operations' not a list (expecting error).")
        with pytest.raises(TypeError, match="The 'chain' method requires a list of 'operations' in its parameters."):
            handler.execute(dataframe=sample_df, method="chain", params=params)

    def test_execute_invalid_operation_group_format(self, sample_df: pd.DataFrame):
        """Ensures ValueError is raised for malformed operation groups."""
        print(f"\n--- test_execute_invalid_operation_group_format ---")
        handler = ColumnNameStringHandler()
        
        # Test case 1: Group is not a dict
        params_not_dict = {"operations": ["not a dict"]}
        print(f"Attempting to execute with non-dict operation group (expecting error).")
        with pytest.raises(ValueError, match="Each item in 'operations' must be a dictionary with 'select' and 'apply' keys."):
            handler.execute(dataframe=sample_df, method="chain", params=params_not_dict)
            
        # Test case 2: Group missing 'select'
        params_missing_select = {"operations": [{"apply": []}]}
        print(f"Attempting to execute with operation group missing 'select' (expecting error).")
        with pytest.raises(ValueError, match="Each item in 'operations' must be a dictionary with 'select' and 'apply' keys."):
            handler.execute(dataframe=sample_df, method="chain", params=params_missing_select)

        # Test case 3: Group missing 'apply'
        params_missing_apply = {"operations": [{"select": {}}]}
        print(f"Attempting to execute with operation group missing 'apply' (expecting error).")
        with pytest.raises(ValueError, match="Each item in 'operations' must be a dictionary with 'select' and 'apply' keys."):
            handler.execute(dataframe=sample_df, method="chain", params=params_missing_apply)

    def test_execute_disallowed_operation(self, sample_df: pd.DataFrame):
        """
        Ensures a ValueError is raised if an operation not in ColumnNameStringHandler.COLUMN_NAME_OPS
        is attempted. This tests the coupling of allowed_ops.
        """
        print(f"\n--- test_execute_disallowed_operation ---")
        handler = ColumnNameStringHandler()
        # 'foobar' is highly unlikely to be in the default COLUMN_NAME_OPS
        params = {
            "operations": [
                {
                    "select": {"type": "name", "value": "col_A"},
                    "apply": [{"op": "foobar"}] 
                }
            ]
        }
        print(f"Attempting to execute with disallowed operation 'foobar' (expecting error).")
        with pytest.raises(ValueError, match="Operation 'foobar' is not allowed by this handler"):
            handler.execute(dataframe=sample_df, method="chain", params=params)