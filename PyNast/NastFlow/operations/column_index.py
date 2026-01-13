from __future__ import annotations
import pandas as pd
from typing import Any, Dict, Optional, Callable

from ..core.interfaces import IPipelineOperation
from ..core.selectors.factory import SelectorFactory, parse_and_validate_selector_dsl


def apply_column_transformation(
    dataframe: pd.DataFrame,
    selection_dsl: Dict[str, Any],
    transformation_func: Callable[[pd.Index], pd.Index]
    ) -> pd.DataFrame:
    """
    Applies a generic transformation function to selected column names.

    Args:
        dataframe: The input pandas DataFrame.
        selection_dsl: A dictionary representing the selector DSL.
        transformation_func: A callable function that takes a pandas Index 
                             of selected columns and returns a transformed Index.
    
    Returns:
        A new DataFrame with the transformed column names.
    """
    if dataframe is None:
        raise ValueError("Input DataFrame is required.")

    factory = SelectorFactory()
    spec = parse_and_validate_selector_dsl(selection_dsl)
    selector = factory.create_from_spec(spec)
    
    selected_cols = selector.select(dataframe.columns)
    
    if selected_cols.empty:
        return dataframe.copy()

    # Apply the decoupled transformation logic
    transformed_cols = transformation_func(selected_cols)
    
    # Create the mapping and apply the rename
    rename_mapping = dict(zip(selected_cols, transformed_cols))
    df_copy = dataframe.copy()
    final_df = df_copy.rename(columns=rename_mapping)
    
    return final_df


def add_prefix_handler(dataframe: pd.DataFrame, prefix: str, selection_dsl: Dict[str, Any]) -> pd.DataFrame:
    """Adds a prefix to selected column names in a DataFrame."""
    if not isinstance(prefix, str):
        raise TypeError("Parameter 'prefix' must be a string.")
    return apply_column_transformation(
        dataframe,
        selection_dsl,
        lambda cols: prefix + cols.astype(str)
    )

def add_suffix_handler(dataframe: pd.DataFrame, suffix: str, selection_dsl: Dict[str, Any]) -> pd.DataFrame:
    """Adds a suffix to selected column names in a DataFrame."""
    if not isinstance(suffix, str):
        raise TypeError("Parameter 'suffix' must be a string.")
    return apply_column_transformation(
        dataframe,
        selection_dsl,
        lambda cols: cols.astype(str) + suffix
    )

def remove_prefix_handler(dataframe: pd.DataFrame, prefix: str, selection_dsl: Dict[str, Any]) -> pd.DataFrame:
    """Removes a prefix from selected column names in a DataFrame."""
    if not isinstance(prefix, str):
        raise TypeError("Parameter 'prefix' must be a string.")
    return apply_column_transformation(
        dataframe,
        selection_dsl,
        lambda cols: cols.str.removeprefix(prefix)
    )

def remove_suffix_handler(dataframe: pd.DataFrame, suffix: str, selection_dsl: Dict[str, Any]) -> pd.DataFrame:
    """Removes a suffix from selected column names in a DataFrame."""
    if not isinstance(suffix, str):
        raise TypeError("Parameter 'suffix' must be a string.")
    return apply_column_transformation(
        dataframe,
        selection_dsl,
        lambda cols: cols.str.removesuffix(suffix)
    )


class ColumnIndexHandler(IPipelineOperation):
    """
    IPipelineOperation handler for manipulating DataFrame indices and columns,
    altering the schema directly.
    """

    SUPPORTED_METHODS = {
        "set_index": pd.DataFrame.set_index,
        "reset_index": pd.DataFrame.reset_index,
        "rename_axis": pd.DataFrame.rename_axis,
        "transpose": pd.DataFrame.transpose
    }

    def execute(
        self,
        dataframe: Optional[pd.DataFrame],
        method: str,
        params: Dict[str, Any],
        **kwargs: Any
    ) -> Optional[pd.DataFrame]:
        """
        Executes an index or column manipulation method on the DataFrame.
        """
        if dataframe is None:
            raise ValueError("ColumnIndexHandler requires an input DataFrame.")

        if method not in self.SUPPORTED_METHODS:
            supported = ", ".join(self.SUPPORTED_METHODS.keys())
            raise ValueError(f"Method '{method}' is not supported by ColumnIndexHandler. Supported methods are: [{supported}]")
        
        pd_method = self.SUPPORTED_METHODS[method]
        return pd_method(dataframe, **params)


class ColumnAffixHandler(IPipelineOperation):
    """
    IPipelineOperation handler for adding or removing prefixes and suffixes
    from selected column names using a DSL.
    """
    SUPPORTED_METHODS = {
        "add_prefix": add_prefix_handler,
        "add_suffix": add_suffix_handler,
        "remove_prefix": remove_prefix_handler,
        "remove_suffix": remove_suffix_handler
    }

    def execute(
        self,
        dataframe: Optional[pd.DataFrame],
        method: str,
        params: Dict[str, Any],
        **kwargs: Any
    ) -> Optional[pd.DataFrame]:
        """
        Executes an affix-related method on the DataFrame.
        """
        if dataframe is None:
            raise ValueError("ColumnAffixHandler requires an input DataFrame.")

        if method not in self.SUPPORTED_METHODS:
            supported = ", ".join(self.SUPPORTED_METHODS.keys())
            raise ValueError(f"Method '{method}' is not supported by ColumnAffixHandler. Supported methods are: [{supported}]")
        
        handler_func = self.SUPPORTED_METHODS[method]
        return handler_func(dataframe, **params)
