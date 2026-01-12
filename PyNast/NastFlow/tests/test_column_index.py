from __future__ import annotations
import pytest
import pandas as pd
from PyNast.NastFlow.operations.column_index import (
    ColumnIndexHandler,
    add_prefix_handler # Import the new function
)
from PyNast.NastFlow.core.selectors.factory import SelectorFactory, parse_and_validate_selector_dsl
from PyNast.NastFlow.core.selectors.specs import SelectorSpec

@pytest.fixture
def sample_df() -> pd.DataFrame:
    """Provides a sample DataFrame for testing ColumnIndexHandler."""
    return pd.DataFrame({
        "id": [1, 2, 3],
        "value_a": [10, 20, 30],
        "value_b": [True, False, True],
        "category": ["X", "Y", "X"],
        "price": [1.1, 2.2, 3.3]
    })

@pytest.fixture
def df_with_custom_index(sample_df: pd.DataFrame) -> pd.DataFrame:
    """Provides a sample DataFrame with a custom index."""
    return sample_df.set_index("id")

@pytest.fixture
def df_with_prefix_suffix() -> pd.DataFrame:
    """Provides a DataFrame with prefixed and suffixed columns for testing."""
    return pd.DataFrame({
        "pre_id": [1, 2, 3],
        "pre_value": [10, 20, 30],
        "id_suf": [4, 5, 6],
        "value_suf": [40, 50, 60]
    })

class TestColumnIndexHandler:
    """
    Tests for the ColumnIndexHandler class, ensuring its `execute` method
    properly manipulates DataFrame indices and columns.
    """
    def test_set_index_single_column(self, sample_df: pd.DataFrame):
        """
        Tests that set_index correctly promotes a single column to the DataFrame index.
        This test is expected to fail initially as ColumnIndexHandler is not yet fully implemented.
        """
        handler = ColumnIndexHandler()
        params = {"keys": "id", "drop": True} # Drop the column after setting as index

        print(f"\n--- test_set_index_single_column ---")
        print(f"Initial DataFrame columns: {sample_df.columns.tolist()}")
        print(f"Initial DataFrame index name: {sample_df.index.name}")
        
        result_df = handler.execute(dataframe=sample_df, method="set_index", params=params)
        
        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        print(f"Resulting DataFrame index name: {result_df.index.name}")
        print(f"Resulting DataFrame index values: {result_df.index.tolist()}")

        assert result_df.index.name == "id"
        assert "id" not in result_df.columns # Should be dropped
        assert isinstance(result_df.index, pd.Index)

    def test_reset_index(self, df_with_custom_index: pd.DataFrame):
        """
        Tests that reset_index correctly converts the index back to a column.
        This test is expected to fail initially.
        """
        handler = ColumnIndexHandler()
        params = {"drop": False} # Keep the old index as a new column

        print(f"\n--- test_reset_index ---")
        print(f"Initial DataFrame columns: {df_with_custom_index.columns.tolist()}")
        print(f"Initial DataFrame index name: {df_with_custom_index.index.name}")
        print(f"Initial DataFrame index values: {df_with_custom_index.index.tolist()}")
        
        result_df = handler.execute(dataframe=df_with_custom_index, method="reset_index", params=params)
        
        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        print(f"Resulting DataFrame index name: {result_df.index.name}")
        print(f"Resulting DataFrame index values: {result_df.index.tolist()}")

        assert result_df.index.name is None # Default index
        assert "id" in result_df.columns # Old index should be a column
        assert isinstance(result_df.index, pd.RangeIndex)

    def test_rename_axis_index(self, sample_df: pd.DataFrame):
        """
        Tests that rename_axis correctly changes the name of the DataFrame's index.
        This test is expected to fail initially.
        """
        handler = ColumnIndexHandler()
        params = {"mapper": "New Index Name", "axis": "index"}

        print(f"\n--- test_rename_axis_index ---")
        print(f"Initial DataFrame index name: {sample_df.index.name}")
        
        result_df = handler.execute(dataframe=sample_df, method="rename_axis", params=params)
        
        print(f"Resulting DataFrame index name: {result_df.index.name}")

        assert result_df.index.name == "New Index Name"

    def test_rename_axis_columns(self, sample_df: pd.DataFrame):
        """
        Tests that rename_axis correctly changes the name of the DataFrame's columns axis.
        This test is expected to fail initially.
        """
        handler = ColumnIndexHandler()
        params = {"mapper": "New Columns Name", "axis": "columns"}

        print(f"\n--- test_rename_axis_columns ---")
        print(f"Initial DataFrame columns axis name: {sample_df.columns.name}")
        
        result_df = handler.execute(dataframe=sample_df, method="rename_axis", params=params)
        
        print(f"Resulting DataFrame columns axis name: {result_df.columns.name}")

        assert result_df.columns.name == "New Columns Name"

    def test_transpose(self, sample_df: pd.DataFrame):
        """
        Tests that transpose correctly swaps the DataFrame's rows and columns.
        This test is expected to fail initially.
        """
        handler = ColumnIndexHandler()
        params = {} # transpose takes no parameters

        print(f"\n--- test_transpose ---")
        print(f"Initial DataFrame shape: {sample_df.shape}")
        print(f"Initial DataFrame columns: {sample_df.columns.tolist()}")
        print(f"Initial DataFrame index: {sample_df.index.tolist()}")
        
        result_df = handler.execute(dataframe=sample_df, method="transpose", params=params)
        
        print(f"Resulting DataFrame shape: {result_df.shape}")
        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        print(f"Resulting DataFrame index: {result_df.index.tolist()}")

        assert result_df.shape == (sample_df.shape[1], sample_df.shape[0])
        assert result_df.columns.tolist() == sample_df.index.tolist()
        assert result_df.index.tolist() == sample_df.columns.tolist()

    def test_none_dataframe_input(self):
        """
        Tests that a ValueError is raised when None is passed as the input dataframe.
        """
        handler = ColumnIndexHandler()
        params = {} # params don't matter for this test
        print(f"\n--- test_none_dataframe_input ---")
        print(f"Attempting to execute with None dataframe (expecting ValueError).")
        with pytest.raises(ValueError, match="ColumnIndexHandler requires an input DataFrame."):
            handler.execute(dataframe=None, method="set_index", params=params) # method doesn't strictly matter

    def test_unsupported_method(self, sample_df: pd.DataFrame):
        """
        Tests that a ValueError is raised when an unsupported method is requested.
        """
        handler = ColumnIndexHandler()
        params = {}
        print(f"\n--- test_unsupported_method ---")
        print(f"Attempting to execute with unsupported method 'invalid_method' (expecting ValueError).")
        with pytest.raises(ValueError, match="Method 'invalid_method' is not supported by ColumnIndexHandler."):
            handler.execute(dataframe=sample_df, method="invalid_method", params=params)

    def test_invalid_set_index_params(self, sample_df: pd.DataFrame):
        """
        Tests that underlying pandas errors are propagated for invalid parameters,
        e.g., trying to set a non-existent column as index.
        """
        handler = ColumnIndexHandler()
        params = {"keys": "non_existent_column"}
        print(f"\n--- test_invalid_set_index_params ---")
        print(f"Attempting to set_index with non-existent column (expecting KeyError).")
        with pytest.raises(KeyError, match="non_existent_column"):
            handler.execute(dataframe=sample_df, method="set_index", params=params)

    def test_add_prefix(self, sample_df: pd.DataFrame):
        """
        Tests that add_prefix correctly adds a prefix to all column names.
        This test is expected to fail initially.
        """
        handler = ColumnIndexHandler()
        params = {"prefix": "test_"}
        print(f"\n--- test_add_prefix ---")
        print(f"Initial DataFrame columns: {sample_df.columns.tolist()}")

        result_df = handler.execute(dataframe=sample_df, method="add_prefix", params=params)

        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        expected_columns = ["test_id", "test_value_a", "test_value_b", "test_category", "test_price"]
        assert result_df.columns.tolist() == expected_columns

    def test_add_suffix(self, sample_df: pd.DataFrame):
        """
        Tests that add_suffix correctly adds a suffix to all column names.
        This test is expected to fail initially.
        """
        handler = ColumnIndexHandler()
        params = {"suffix": "_test"}
        print(f"\n--- test_add_suffix ---")
        print(f"Initial DataFrame columns: {sample_df.columns.tolist()}")

        result_df = handler.execute(dataframe=sample_df, method="add_suffix", params=params)

        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        expected_columns = ["id_test", "value_a_test", "value_b_test", "category_test", "price_test"]
        assert result_df.columns.tolist() == expected_columns
    
    def test_remove_prefix(self, df_with_prefix_suffix: pd.DataFrame):
        """
        Tests that remove_prefix correctly removes a prefix from column names.
        This test is expected to fail initially.
        """
        handler = ColumnIndexHandler()
        params = {"prefix": "pre_"}
        print(f"\n--- test_remove_prefix ---")
        print(f"Initial DataFrame columns: {df_with_prefix_suffix.columns.tolist()}")

        # We only apply this to the columns that have the prefix to avoid changing others
        df_to_test = df_with_prefix_suffix[['pre_id', 'pre_value']]
        result_df = handler.execute(dataframe=df_to_test, method="remove_prefix", params=params)

        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        expected_columns = ["id", "value"]
        assert result_df.columns.tolist() == expected_columns

    def test_remove_suffix(self, df_with_prefix_suffix: pd.DataFrame):
        """
        Tests that remove_suffix correctly removes a suffix from column names.
        This test is expected to fail initially.
        """
        handler = ColumnIndexHandler()
        params = {"suffix": "_suf"}
        print(f"\n--- test_remove_suffix ---")
        print(f"Initial DataFrame columns: {df_with_prefix_suffix.columns.tolist()}")

        df_to_test = df_with_prefix_suffix[['id_suf', 'value_suf']]
        result_df = handler.execute(dataframe=df_to_test, method="remove_suffix", params=params)

        print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")
        expected_columns = ["id", "value"]
        assert result_df.columns.tolist() == expected_columns

def test_add_prefix_handler_subset_selection(sample_df: pd.DataFrame):
    """
    Tests that add_prefix_handler correctly adds a prefix only to selected columns.
    This test is expected to fail initially as add_prefix_handler is not yet implemented.
    """
    prefix = "new_"
    selection_dsl = {"type": "starts_with", "value": "value"} # Selects 'value_a', 'value_b'

    print(f"\n--- test_add_prefix_handler_subset_selection ---")
    print(f"Initial DataFrame columns: {sample_df.columns.tolist()}")
    
    result_df = add_prefix_handler(dataframe=sample_df, prefix=prefix, selection_dsl=selection_dsl)
    
    print(f"Resulting DataFrame columns: {result_df.columns.tolist()}")

    expected_columns = ["id", "new_value_a", "new_value_b", "category", "price"]
    assert result_df.columns.tolist() == expected_columns
    assert sample_df.columns.tolist() == ["id", "value_a", "value_b", "category", "price"] # Ensure original is unchanged



    
