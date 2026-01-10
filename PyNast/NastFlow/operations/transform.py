# In PyNast/NastFlow/operations/transform.py
from __future__ import annotations
import pandas as pd
from typing import Dict, Any, Optional, Callable
from ..core.interfaces import IPipelineOperation

# ==============================================================================
# Pure Transformation Functions
# ==============================================================================

def handle_assign(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """
    Creates or updates columns in the DataFrame based on the provided logic.
    """
    assignments = {}
    for col_name, value in params.items():
        if isinstance(value, str) and value.strip().startswith("lambda"):
            try:
                # WARNING: Using eval on user-generated logic
                func = eval(value)
                assignments[col_name] = func
            except Exception as e:
                raise ValueError(f"Error evaluating lambda for column '{col_name}': {e}")
        else:
            assignments[col_name] = value
    return data.assign(**assignments)

def handle_apply(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """
    Applies a function along an axis of the DataFrame.
    """
    current_params = params.copy()
    func_str = current_params.get('func')
    if isinstance(func_str, str) and func_str.strip().startswith('lambda'):
        try:
            current_params['func'] = eval(func_str)
        except Exception as e:
            raise ValueError(f"Error evaluating lambda for 'apply': {e}")
    return data.apply(**current_params)

def handle_cut(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """
    Segments and sorts data values into bins.
    """
    current_params = params.copy()
    column_name = current_params.pop('column', None)
    if not column_name or column_name not in data.columns:
        raise ValueError(f"Column '{column_name}' required for 'cut'.")
    
    binned_series = pd.cut(data[column_name], **current_params)
    return data.assign(**{column_name: binned_series})

def handle_qcut(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """
    Quantile-based discretization function.
    """
    current_params = params.copy()
    column_name = current_params.pop('column', None)
    if not column_name or column_name not in data.columns:
        raise ValueError(f"Column '{column_name}' required for 'qcut'.")
    
    binned_series = pd.qcut(data[column_name], **current_params)
    return data.assign(**{column_name: binned_series})

def handle_to_datetime(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """
    Converts a column to datetime objects.
    """
    current_params = params.copy()
    column_name = current_params.pop('column', None)
    if not column_name or column_name not in data.columns:
        raise ValueError(f"Column '{column_name}' required for 'to_datetime'.")
    
    converted = pd.to_datetime(data[column_name], **current_params)
    return data.assign(**{column_name: converted})

def handle_clip(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Trim values at input threshold(s)."""
    current_params = params.copy()
    inplace = current_params.pop('inplace', False)
    if inplace:
        data.clip(**current_params, inplace=True)
        return data
    return data.clip(**current_params)

def handle_rename(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Alter axes labels."""
    current_params = params.copy()
    inplace = current_params.pop('inplace', False)
    if inplace:
        data.rename(**current_params, inplace=True)
        return data
    return data.rename(**current_params)

def handle_fillna(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Fill NA/NaN values using the specified method."""
    current_params = params.copy()
    inplace = current_params.pop('inplace', False)
    if inplace:
        data.fillna(**current_params, inplace=True)
        return data
    return data.fillna(**current_params)

def handle_dropna(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Remove missing values."""
    current_params = params.copy()
    inplace = current_params.pop('inplace', False)
    if inplace:
        data.dropna(**current_params, inplace=True)
        return data
    return data.dropna(**current_params)

def handle_replace(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Replace values given in to_replace with value."""
    current_params = params.copy()
    inplace = current_params.pop('inplace', False)
    if inplace:
        data.replace(**current_params, inplace=True)
        return data
    return data.replace(**current_params)

def handle_astype(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Cast a pandas object to a specified dtype."""
    return data.astype(**params)

def handle_drop_duplicates(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Return DataFrame with duplicate rows removed."""
    current_params = params.copy()
    inplace = current_params.pop('inplace', False)
    if inplace:
        data.drop_duplicates(**current_params, inplace=True)
        return data
    return data.drop_duplicates(**current_params)

# ==============================================================================
# Default Registry Map
# ==============================================================================

DATA_TRANSFORM_REGISTRY = {
    "fillna": handle_fillna,
    "dropna": handle_dropna,
    "replace": handle_replace,
    "astype": handle_astype,
    "apply": handle_apply,
    "rename": handle_rename,
    "drop_duplicates": handle_drop_duplicates,
    "assign": handle_assign,
    "clip": handle_clip,
    "to_datetime": handle_to_datetime,
    "cut": handle_cut,
    "qcut": handle_qcut,
}

# ==============================================================================
# Dispatcher Class
# ==============================================================================

class DataTransformHandler(IPipelineOperation):
    """
    Handler for the 'DataTransform' operation family.
    
    It acts as a dispatcher, delegating execution to specific pure functions
    registered in its method_registry.
    """

    def __init__(self, method_registry: Dict[str, Callable]):
        self._method_registry = method_registry

    def execute(self, 
                dataframe: Optional[pd.DataFrame], 
                method: str, 
                params: Dict[str, Any],
                **kwargs: Any
               ) -> Optional[pd.DataFrame]:
        
        if dataframe is None:
            raise ValueError(f"Method '{method}' in family 'DataTransform' requires an input DataFrame.")
            
        handler = self._method_registry.get(method)
        if not handler:
            raise ValueError(f"Unsupported method '{method}' in operation family 'DataTransform'.")
            
        return handler(dataframe, params)