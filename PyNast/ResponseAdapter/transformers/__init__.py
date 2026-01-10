"""
Transformers Package
====================

This package contains the V2 class-based transformer architecture, including
the ITransformer interface, the BaseTransformer implementation, and concrete
transformer classes.

It also implements a lazy-loading mechanism to defer the import of transformers
and their dependencies until they are actually used. This improves application
startup time, especially for transformers that rely on heavy third-party
libraries.
"""

import importlib
from typing import Tuple, List

# --- 1. Define Publicly Available Names ---
# This dictionary maps the names we want to expose to the module where they live.
# The key is the attribute to be imported (e.g., "DataFrameToRecordsTransformer").
# The value is the module path to import from (e.g., ".transformers").


from .interfaces import ITransformer
from .base import ResponseTransformer
from .transformers import DataFrameToRecordsTransformer, PassthroughTransformer
from .typing import TypeValidator

__all__ = [
    "ITransformer",
    "ResponseTransformer",
    "DataFrameToRecordsTransformer",
    "PassthroughTransformer",
    "TypeValidator"
]


_LAZY_IMPORTS = {

    # --- Example of a future heavy transformer ---
    # "HeavyNLPTransformer": ".heavy_nlp_transformer",
}

# --- 2. Implement PEP 562 -- Lazy Loading ---

def __getattr__(name: str) -> object:
    """
    Lazily imports an attribute from the transformers package.

    This function is called by the Python interpreter only when an attribute
    is accessed that is not already defined in this module's namespace.

    Args:
        name (str): The name of the attribute to import.

    Returns:
        object: The imported attribute (class, function, etc.).

    Raises:
        AttributeError: If the name is not a valid, lazy-loadable attribute.
    """
    if name in _LAZY_IMPORTS:
        # The module path (e.g., ".transformers")
        module_path = _LAZY_IMPORTS[name]
        
        try:
            # Import the module (e.g., PyNast.ResponseAdapter.transformers.transformers)
            module = importlib.import_module(module_path, __name__)
            # Get the attribute from the imported module
            return getattr(module, name)
        except (ImportError, AttributeError) as e:
            # This provides a clear error if something goes wrong during import
            raise ImportError(f"Failed to lazy-load '{name}' from '{module_path}'.") from e
    
    # If the name is not in our lazy-import map, raise the standard error.
    raise AttributeError(f"Module '{__name__}' has no attribute '{name}'")


def __dir__() -> List[str]:
    """
    Provides a list of available names for introspection tools (e.g., tab-completion).
    
    This ensures that tools like IDEs and `help()` know about the lazy-loaded
    attributes.
    """
    # Combine the standard module attributes with our lazy-loaded ones.
    return list(globals().keys()) + list(_LAZY_IMPORTS.keys())
