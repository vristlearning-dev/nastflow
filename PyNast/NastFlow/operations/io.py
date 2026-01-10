# In PyNast/NastFlow/operations/io.py
from __future__ import annotations
import pandas as pd
from typing import Dict, Any, Optional, Callable
from ..core.interfaces import IPipelineOperation

# ==============================================================================
# Pure Data I/O Functions
# ==============================================================================

# --- Readers (Input) ---

def handle_read_csv(data: Optional[pd.DataFrame], params: Dict[str, Any]) -> pd.DataFrame:
    """Read a comma-separated values (csv) file into DataFrame."""
    return pd.read_csv(**params)

def handle_read_excel(data: Optional[pd.DataFrame], params: Dict[str, Any]) -> pd.DataFrame:
    """Read an Excel file into a pandas DataFrame."""
    return pd.read_excel(**params)

def handle_read_json(data: Optional[pd.DataFrame], params: Dict[str, Any]) -> pd.DataFrame:
    """Convert a JSON string to pandas object."""
    return pd.read_json(**params)

def handle_read_sql(data: Optional[pd.DataFrame], params: Dict[str, Any]) -> pd.DataFrame:
    """Read SQL query or database table into a DataFrame."""
    return pd.read_sql(**params)

def handle_read_parquet(data: Optional[pd.DataFrame], params: Dict[str, Any]) -> pd.DataFrame:
    """Load a parquet object from the file path, returning a DataFrame."""
    return pd.read_parquet(**params)

def handle_read_pickle(data: Optional[pd.DataFrame], params: Dict[str, Any]) -> pd.DataFrame:
    """Load pickled pandas object (or any object) from file."""
    return pd.read_pickle(**params)

# --- Writers (Output) ---

def handle_to_csv(data: pd.DataFrame, params: Dict[str, Any]) -> None:
    """Write object to a comma-separated values (csv) file."""
    data.to_csv(**params)
    return None

def handle_to_excel(data: pd.DataFrame, params: Dict[str, Any]) -> None:
    """Write object to an Excel sheet."""
    data.to_excel(**params)
    return None

def handle_to_json(data: pd.DataFrame, params: Dict[str, Any]) -> None:
    """Convert the object to a JSON string."""
    data.to_json(**params)
    return None

def handle_to_sql(data: pd.DataFrame, params: Dict[str, Any]) -> None:
    """Write records stored in a DataFrame to a SQL database."""
    data.to_sql(**params)
    return None

def handle_to_parquet(data: pd.DataFrame, params: Dict[str, Any]) -> None:
    """Write a DataFrame to the binary parquet format."""
    data.to_parquet(**params)
    return None

def handle_to_pickle(data: pd.DataFrame, params: Dict[str, Any]) -> None:
    """Pickle (serialize) object to file."""
    data.to_pickle(**params)
    return None

# ==============================================================================
# Default Registry Map
# ==============================================================================

DATA_IO_REGISTRY = {
    # Readers
    "read_csv": handle_read_csv,
    "read_excel": handle_read_excel,
    "read_json": handle_read_json,
    "read_sql": handle_read_sql,
    "read_parquet": handle_read_parquet,
    "read_pickle": handle_read_pickle,
    
    # Writers
    "to_csv": handle_to_csv,
    "to_excel": handle_to_excel,
    "to_json": handle_to_json,
    "to_sql": handle_to_sql,
    "to_parquet": handle_to_parquet,
    "to_pickle": handle_to_pickle,
}

# ==============================================================================
# Dispatcher Class
# ==============================================================================

class DataIOHandler(IPipelineOperation):
    """
    Handler for the 'DataIO' operation family.
    Manages reading from and writing to external data sources.
    """
    def __init__(self, method_registry: Dict[str, Callable]):
        self._method_registry = method_registry

    def execute(self, dataframe: Optional[pd.DataFrame], method: str, params: Dict[str, Any], **kwargs: Any) -> Optional[pd.DataFrame]:
        # Readers don't need input dataframe
        if method.startswith("read_"):
            handler = self._method_registry.get(method)
            if not handler:
                raise ValueError(f"Unsupported read method '{method}' in operation family 'DataIO'.")
            return handler(None, params)
        
        # Writers need input dataframe
        elif method.startswith("to_"):
            if dataframe is None:
                raise ValueError(f"Method '{method}' in family 'DataIO' requires an input DataFrame.")
            handler = self._method_registry.get(method)
            if not handler:
                raise ValueError(f"Unsupported write method '{method}' in operation family 'DataIO'.")
            return handler(dataframe, params)
            
        else:
            raise ValueError(f"Method '{method}' does not follow 'read_' or 'to_' convention for DataIO.")
