# In PyNast/NastFlow/operations/quality.py
from __future__ import annotations
import pandas as pd
from typing import Dict, Any, Optional, Callable
from ..core.interfaces import IPipelineOperation

# ==============================================================================
# Pure Data Quality Functions
# ==============================================================================

def handle_dropna(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Remove missing values."""
    current_params = params.copy()
    inplace = current_params.pop('inplace', False)
    if inplace:
        data.dropna(**current_params, inplace=True)
        return data
    return data.dropna(**current_params)

def handle_fillna(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Fill NA/NaN values using the specified method."""
    current_params = params.copy()
    inplace = current_params.pop('inplace', False)
    if inplace:
        data.fillna(**current_params, inplace=True)
        return data
    return data.fillna(**current_params)

def handle_drop_duplicates(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Return DataFrame with duplicate rows removed."""
    current_params = params.copy()
    inplace = current_params.pop('inplace', False)
    if inplace:
        data.drop_duplicates(**current_params, inplace=True)
        return data
    return data.drop_duplicates(**current_params)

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

def handle_interpolate(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Interpolate values according to different methods."""
    current_params = params.copy()
    inplace = current_params.pop('inplace', False)
    if inplace:
        data.interpolate(**current_params, inplace=True)
        return data
    return data.interpolate(**current_params)

# ==============================================================================
# Default Registry Map
# ==============================================================================

DATA_QUALITY_REGISTRY = {
    "dropna": handle_dropna,
    "fillna": handle_fillna,
    "drop_duplicates": handle_drop_duplicates,
    "replace": handle_replace,
    "astype": handle_astype,
    "interpolate": handle_interpolate,
}

# ==============================================================================
# Dispatcher Class
# ==============================================================================

class DataQualityHandler(IPipelineOperation):
    """
    Handler for the 'DataQuality' operation family.
    Manages data cleaning and hygiene operations.
    """
    def __init__(self, method_registry: Dict[str, Callable]):
        self._method_registry = method_registry

    def execute(self, dataframe: Optional[pd.DataFrame], method: str, params: Dict[str, Any], **kwargs: Any) -> Optional[pd.DataFrame]:
        if dataframe is None:
            raise ValueError(f"Method '{method}' in family 'DataQuality' requires an input DataFrame.")
        handler = self._method_registry.get(method)
        if not handler:
            raise ValueError(f"Unsupported method '{method}' in operation family 'DataQuality'.")
        return handler(dataframe, params)
