# In PyNast/NastFlow/operations/aggregate.py
from __future__ import annotations
import pandas as pd
from typing import Dict, Any, Optional, Callable, Union
from ..core.interfaces import IPipelineOperation

# ==============================================================================
# Pure Aggregation Functions
# ==============================================================================

def handle_groupby(data: pd.DataFrame, params: Dict[str, Any]) -> pd.core.groupby.DataFrameGroupBy:
    """Groups DataFrame using a mapper or by a series of columns."""
    return data.groupby(**params)

def handle_agg(data: Union[pd.DataFrame, pd.core.groupby.DataFrameGroupBy], params: Dict[str, Any]) -> pd.DataFrame:
    """Aggregate using one or more operations over the specified axis."""
    return data.agg(**params)

def handle_rolling(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Provides rolling window calculations."""
    current_params = params.copy()
    func = current_params.pop('func', 'mean')
    return getattr(data.rolling(**current_params), func)()

def handle_corr(data: pd.DataFrame, params: Dict[str, Any]) -> pd.DataFrame:
    """Compute pairwise correlation of columns."""
    return data.corr(**params)

# ==============================================================================
# Default Registry Map
# ==============================================================================

DATA_AGGREGATE_REGISTRY = {
    "groupby": handle_groupby,
    "agg": handle_agg,
    "aggregate": handle_agg,
    "rolling": handle_rolling,
    "corr": handle_corr,
}

# ==============================================================================
# Dispatcher Class
# ==============================================================================

class DataAggregateHandler(IPipelineOperation):
    """
    Handler for the 'DataAggregate' operation family.
    Manages grouping, rolling windows, and statistical aggregations.
    """
    def __init__(self, method_registry: Dict[str, Callable]):
        self._method_registry = method_registry

    def execute(self, dataframe: Optional[pd.DataFrame], method: str, params: Dict[str, Any], **kwargs: Any) -> Optional[pd.DataFrame]:
        if dataframe is None:
            raise ValueError(f"Method '{method}' in family 'DataAggregate' requires an input DataFrame.")
        handler = self._method_registry.get(method)
        if not handler:
            raise ValueError(f"Unsupported method '{method}' in operation family 'DataAggregate'.")
        return handler(dataframe, params)
