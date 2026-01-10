# In PyNast/NastFlow/operations/reshape.py
from __future__ import annotations
import pandas as pd
from typing import Dict, Any, Optional, Callable, List
from ..core.interfaces import IPipelineOperation

# ==============================================================================
# Pure Reshape Functions
# ==============================================================================

def handle_sort_values(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Sort by the values along either axis."""
    return data.sort_values(**params)

def handle_pivot_table(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Create a spreadsheet-style pivot table as a DataFrame."""
    return data.pivot_table(**params)

def handle_melt(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Unpivot a DataFrame from wide to long format."""
    return data.melt(**params)

def handle_merge(data: pd.DataFrame, params: Dict[str, Any], **kwargs: Any) -> pd.DataFrame:
    """Merge DataFrame or named Series objects with a database-style join."""
    right = kwargs.get('right_df')
    if right is None:
        raise ValueError("Method 'merge' requires 'right_df' passed in kwargs.")
    return data.merge(right, **params)

# ==============================================================================
# Default Registry Map
# ==============================================================================

DATA_RESHAPE_REGISTRY = {
    "sort_values": handle_sort_values,
    "pivot_table": handle_pivot_table,
    "melt": handle_melt,
    "merge": handle_merge,
}

# ==============================================================================
# Dispatcher Class
# ==============================================================================

class DataReshapeHandler(IPipelineOperation):
    """
    Handler for the 'DataReshape' operation family.
    Manages structural changes like sorting, pivoting, and merging.
    """
    def __init__(self, method_registry: Dict[str, Callable]):
        self._method_registry = method_registry

    def execute(self, dataframe: Optional[pd.DataFrame], method: str, params: Dict[str, Any], **kwargs: Any) -> Optional[pd.DataFrame]:
        if dataframe is None:
            raise ValueError(f"Method '{method}' in family 'DataReshape' requires an input DataFrame.")
        handler = self._method_registry.get(method)
        if not handler:
            raise ValueError(f"Unsupported method '{method}' in operation family 'DataReshape'.")
        return handler(dataframe, params, **kwargs)
