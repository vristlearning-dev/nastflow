import pytest
import pandas as pd
from PyNast.NastFlow.operations.column_index import ColumnIndexHandler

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
def df_with_affixes() -> pd.DataFrame:
    """Provides a DataFrame with prefixed and suffixed columns for testing."""
    return pd.DataFrame({
        "data_id": [1, 2, 3],
        "data_value": [10, 20, 30],
        "id_old": [4, 5, 6],
        "value_old": [40, 50, 60]
    })

class TestColumnIndexHandler:
    """
    Tests for the ColumnIndexHandler class, ensuring its `execute` method
    properly handles direct DataFrame structural manipulations.
    """
    
    def test_set_index_single_column(self, sample_df: pd.DataFrame):
        """Tests set_index with before and after head() printout."""
        handler = ColumnIndexHandler()
        params = {"keys": "id", "drop": True}
        
        print("\n--- test_set_index_single_column: Before ---\n", sample_df.head())
        
        result_df = handler.execute(dataframe=sample_df, method="set_index", params=params)
        
        print("\n\n\n--- test_set_index_single_column: After ---\n", result_df.head(), "\n\n\n")

        assert result_df.index.name == "id"
        assert "id" not in result_df.columns
        assert not result_df.index.equals(sample_df.index)

    def test_reset_index(self, df_with_custom_index: pd.DataFrame):
        """Tests reset_index with before and after head() printout."""
        handler = ColumnIndexHandler()
        params = {"drop": False}
        
        print("\n--- test_reset_index: Before ---\n", df_with_custom_index.head())

        result_df = handler.execute(dataframe=df_with_custom_index, method="reset_index", params=params)
        
        print("\n\n\n--- test_reset_index: After ---\n", result_df.head(), "\n\n\n")

        assert result_df.index.name is None
        assert "id" in result_df.columns
        assert isinstance(result_df.index, pd.RangeIndex)

    def test_rename_axis(self, sample_df: pd.DataFrame):
        """Tests rename_axis with before and after head() printout."""
        handler = ColumnIndexHandler()
        params = {"mapper": "NewColumnAxisName", "axis": "columns"}
        
        print("\n--- test_rename_axis: Before ---\n", sample_df.head())

        result_df = handler.execute(dataframe=sample_df, method="rename_axis", params=params)
        
        print("\n\n\n--- test_rename_axis: After ---\n", result_df.head(), "\n\n\n")
        
        assert result_df.columns.name == "NewColumnAxisName"

    def test_transpose(self, sample_df: pd.DataFrame):
        """Tests transpose with before and after head() printout."""
        handler = ColumnIndexHandler()
        params = {}
        
        print("\n--- test_transpose: Before ---\n", sample_df.head())

        result_df = handler.execute(dataframe=sample_df, method="transpose", params=params)
        
        print("\n\n\n--- test_transpose: After ---\n", result_df.head(), "\n\n\n")

        assert result_df.shape == (sample_df.shape[1], sample_df.shape[0])
        assert result_df.columns.tolist() == sample_df.index.tolist()
        assert result_df.index.tolist() == sample_df.columns.tolist()

    def test_add_prefix(self, sample_df: pd.DataFrame):
        """Tests add_prefix correctly adds a prefix to all column names."""
        handler = ColumnIndexHandler()
        params = {"prefix": "new_", "selection_dsl": {"type": "all"}}
        
        print("\n--- test_add_prefix: Before ---\n", sample_df.head())
        
        result_df = handler.execute(dataframe=sample_df, method="add_prefix", params=params)
        
        print("\n\n\n--- test_add_prefix: After ---\n", result_df.head(), "\n\n\n")
        
        assert "new_id" in result_df.columns
        assert "new_value_a" in result_df.columns

    def test_add_suffix(self, sample_df: pd.DataFrame):
        """Tests add_suffix correctly adds a suffix to all column names."""
        handler = ColumnIndexHandler()
        params = {"suffix": "_new", "selection_dsl": {"type": "all"}}

        print("\n--- test_add_suffix: Before ---\n", sample_df.head())

        result_df = handler.execute(dataframe=sample_df, method="add_suffix", params=params)

        print("\n\n\n--- test_add_suffix: After ---\n", result_df.head(), "\n\n\n")

        assert "id_new" in result_df.columns
        assert "value_a_new" in result_df.columns

    def test_remove_prefix(self, df_with_affixes: pd.DataFrame):
        """Tests remove_prefix correctly removes a prefix from selected columns."""
        handler = ColumnIndexHandler()
        params = {"prefix": "data_", "selection_dsl": {"type": "starts_with", "value": "data_"}}
        
        print("\n--- test_remove_prefix: Before ---\n", df_with_affixes.head())
        
        result_df = handler.execute(dataframe=df_with_affixes, method="remove_prefix", params=params)
        
        print("\n\n\n--- test_remove_prefix: After ---\n", result_df.head(), "\n\n\n")
        
        assert "id" in result_df.columns
        assert "value" in result_df.columns
        assert "id_old" in result_df.columns # Should be unchanged

    def test_remove_suffix(self, df_with_affixes: pd.DataFrame):
        """Tests remove_suffix correctly removes a suffix from selected columns."""
        handler = ColumnIndexHandler()
        params = {"suffix": "_old", "selection_dsl": {"type": "ends_with", "value": "_old"}}
        
        print("\n--- test_remove_suffix: Before ---\n", df_with_affixes.head())
        
        result_df = handler.execute(dataframe=df_with_affixes, method="remove_suffix", params=params)
        
        print("\n\n\n--- test_remove_suffix: After ---\n", result_df.head(), "\n\n\n")
        
        assert "id" in result_df.columns
        assert "value" in result_df.columns
        assert "data_id" in result_df.columns # Should be unchanged

    def test_execute_raises_error_for_none_dataframe(self):
        """Ensures a ValueError is raised if the dataframe is None."""
        handler = ColumnIndexHandler()
        with pytest.raises(ValueError, match="ColumnIndexHandler requires an input DataFrame."):
            handler.execute(dataframe=None, method="set_index", params={})

    def test_execute_raises_error_for_unsupported_method(self, sample_df: pd.DataFrame):
        """Ensures a ValueError is raised for an unsupported method string."""
        handler = ColumnIndexHandler()
        with pytest.raises(ValueError, match="Method 'unsupported_method' is not supported"):
            handler.execute(dataframe=sample_df, method="unsupported_method", params={})

    def test_execute_propagates_pandas_errors(self, sample_df: pd.DataFrame):
        """Ensures underlying pandas errors (e.g., KeyError) are propagated."""
        handler = ColumnIndexHandler()
        params = {"keys": "non_existent_col"}
        with pytest.raises(KeyError):
            handler.execute(dataframe=sample_df, method="set_index", params=params)
