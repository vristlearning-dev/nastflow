"""
PyNast.ResponseAdapter.models.schemas
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

This package contains domain-specific Pydantic schemas that represent
structured data after it has been processed from a raw source, but before
it has been assembled into a final client-facing view.

It uses a fully dynamic, lazy-loading mechanism to prevent circular
imports and improve startup performance.
"""
import importlib
from typing import TYPE_CHECKING

# 1. Define a map of all lazily-loaded attributes to their modules.
_LAZY_LOAD_MAP = {
    "ProjectDetailSchema": ".domain_schema",
    "DocumentSchema": ".domain_schema",
    "TableSchema": ".domain_schema",
    "PipelineSchema": ".domain_schema",
    "LayerSchema": ".domain_schema",
    "ErrorSummarySchema": ".domain_schema",
    "DataFrameTableSchema": ".domain_schema",
}

# 2. TYPE_CHECKING block for static analysis and IDE autocompletion.
if TYPE_CHECKING:
    from .domain_schema import (
        ProjectDetailSchema,
        DocumentSchema,
        TableSchema,
        PipelineSchema,
        LayerSchema,
        ErrorSummarySchema,
        DataFrameTableSchema,
    )

# 3. __all__ defines the public API from the lazy load map.
__all__ = list(_LAZY_LOAD_MAP.keys())

# 4. The dynamic __getattr__ function for lazy loading.
def __getattr__(name: str):
    """
    Lazily loads attributes specified in the `_LAZY_LOAD_MAP`.
    """
    if name in _LAZY_LOAD_MAP:
        module_path = _LAZY_LOAD_MAP[name]
        module = importlib.import_module(module_path, __name__)
        globals()[name] = getattr(module, name)
        return globals()[name]

    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")