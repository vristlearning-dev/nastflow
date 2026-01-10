"""
PyNast.ResponseAdapter.models.views
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

This package contains the Pydantic models for all client-facing
UI components, known as "Display Sections".

It uses a fully dynamic, lazy-loading mechanism to prevent circular
imports and improve startup performance.
"""
import importlib
from typing import TYPE_CHECKING

# 1. Define a map of all lazily-loaded attributes to their modules.
_LAZY_LOAD_MAP = {
    # from .base
    "DisplaySection": ".base",
    "DisplaySectionValidationError": ".base",

    # from .cview
    "CardViewSection": ".cview",

    # from .unions
    "AnyDisplaySection": ".unions",

    # from .domain_cviews
    "TablesViewSection": ".domain_cviews",
    "PipelineViewSection": ".domain_cviews",
    "LayerViewSection": ".domain_cviews",
    "ProjectViewSection": ".domain_cviews",
    "ErrorViewSection": ".domain_cviews",
    "RecordViewSection": ".domain_cviews",
}

# 2. TYPE_CHECKING block for static analysis and IDE autocompletion.
if TYPE_CHECKING:
    from .base import DisplaySection, DisplaySectionValidationError
    from .cview import CardViewSection
    from .unions import AnyDisplaySection
    from .domain_cviews import (
        TablesViewSection, PipelineViewSection, LayerViewSection,
        ProjectViewSection, ErrorViewSection, RecordViewSection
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