from __future__ import annotations

"""
PyNast.ResponseAdapter.registries
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

This package provides a centralized, thread-safe, and introspectable
registry system for managing various components of the ResponseAdapter.

It uses a dynamic, lazy-loading mechanism to prevent circular imports
and improve startup performance.
"""
import importlib
from typing import TYPE_CHECKING

# 1. Define a map of lazily-loaded attributes to their modules.
_LAZY_LOAD_MAP = {
    "BaseRegistry": ".base",
    "DBSchemaRegistry": ".django",
    "ResponseProfileRegistry": ".pydantic",
    "SimpleSchemaRegistry": ".pydantic",
    "DataSourceResolverRegistry": ".adapter",
    "ResponseIOTransformerRegistry": ".standard",
    # Add other registries as needed
}

# 2. TYPE_CHECKING block for static analysis and IDE autocompletion.
if TYPE_CHECKING:
    from .base import BaseRegistry
    from .django import DBSchemaRegistry
    from .pydantic import ResponseProfileRegistry, SimpleSchemaRegistry
    from .adapter import DataSourceResolverRegistry
    from .standard import ResponseIOTransformerRegistry

# 4. __all__ defines the public API.
__all__ = list(_LAZY_LOAD_MAP.keys())


# 5. The dynamic __getattr__ function.
def __getattr__(name: str):
    """
    Lazily loads attributes specified in the `_LAZY_LOAD_MAP` to avoid
    importing heavy dependencies until they are explicitly requested.
    """
    if name in _LAZY_LOAD_MAP:
        module_path = _LAZY_LOAD_MAP[name]
        module = importlib.import_module(module_path, __name__)

        globals()[name] = getattr(module, name)
        return globals()[name]

    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
