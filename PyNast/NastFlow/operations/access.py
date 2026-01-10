# In PyNast/NastFlow/operations/access.py
from __future__ import annotations
import pandas as pd
from typing import Dict, Any, Optional, Callable, Union
from ..core.interfaces import IPipelineOperation

# ==============================================================================
# Pure Data Access Functions
# ==============================================================================

def handle_query(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Queries the columns of a DataFrame with a boolean expression."""
    return data.query(**params)

def handle_filter(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Subsets the dataframe rows or columns according to the specified index labels."""
    return data.filter(**params)

def handle_head(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Returns the first n rows."""
    return data.head(**params)

def handle_tail(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Returns the last n rows."""
    return data.tail(**params)

def handle_sample(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Returns a random sample of items from an axis of object."""
    return data.sample(**params)

def handle_drop(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Drops specified labels from rows or columns."""
    current_params = params.copy()
    inplace = current_params.pop('inplace', False)
    if inplace:
        data.drop(**current_params, inplace=True)
        return data
    return data.drop(**current_params)

def handle_loc(data: pd.DataFrame, params: Dict[str, Any]) -> Union[pd.DataFrame, pd.Series]:
    """Access a group of rows and columns by label(s) or a boolean array."""
    rows = params.get('rows')
    cols = params.get('columns')
    if cols is not None:
        return data.loc[rows, cols]
    return data.loc[rows]

def handle_iloc(data: pd.DataFrame, params: Dict[str, Any]) -> Union[pd.DataFrame, pd.Series]:
    """Purely integer-location based indexing for selection by position."""
    rows = params.get('rows')
    cols = params.get('columns')
    if cols is not None:
        return data.iloc[rows, cols]
    return data.iloc[rows]

def handle_select_dtypes(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Returns a subset of the DataFrame's columns based on the column dtypes."""
    return data.select_dtypes(**params)

# ==============================================================================
# Default Registry Map
# ==============================================================================

DATA_ACCESS_REGISTRY = {
    "query": handle_query,
    "filter": handle_filter,
    "head": handle_head,
    "tail": handle_tail,
    "sample": handle_sample,
    "drop": handle_drop,
    "loc": handle_loc,
    "iloc": handle_iloc,
    "select_dtypes": handle_select_dtypes,
}

# ==============================================================================
# Dispatcher Class
# ==============================================================================

class DataAccessHandler(IPipelineOperation):
    """
    Handler for the 'DataAccess' operation family.
    Manages slicing, selection, and filtering operations.
    """
    def __init__(self, method_registry: Dict[str, Callable]):
        self._method_registry = method_registry

    def execute(self, dataframe: Optional[pd.DataFrame], method: str, params: Dict[str, Any], **kwargs: Any) -> Optional[pd.DataFrame]:
        if dataframe is None:
            raise ValueError(f"Method '{method}' in family 'DataAccess' requires an input DataFrame.")
        handler = self._method_registry.get(method)
        if not handler:
            raise ValueError(f"Unsupported method '{method}' in operation family 'DataAccess'.")
        return handler(dataframe, params)
