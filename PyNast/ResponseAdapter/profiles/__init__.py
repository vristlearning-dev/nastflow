"""
PyNast.ResponseAdapter.profiles
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

This package defines the Response Profiles and the strategies for
processing them. It acts as the configuration layer for the V3
response engine.

This __init__.py provides a single, public API for the package,
using a lazy-loading mechanism to avoid circular imports and
improve startup performance.

Public API (Lazily Loaded):
    - ResponseProfile, SectionConfig, DataProviderConfig, etc. (from v3.profile_models)
    - ISectionBuildStrategy, IViewAssembler, etc. (from v3.interfaces)
    - DefaultSectionBuildStrategy (from v3.section_build_strategy)
    - DefaultSchemaProcessor (from v3.schema_processor)
    - DefaultViewAssembler (from v3.view_assembler)
"""
import importlib
from typing import TYPE_CHECKING

# 1. Define a map of lazily-loaded attributes to their modules.
_LAZY_LOAD_MAP = {
    # from v3.profile_models
    "ResponseProfile": ".v3.profile_models",
    "SectionConfig": ".v3.profile_models",
    "DataProviderConfig": ".v3.profile_models",
    "DataSourceConfig": ".v3.profile_models",
    "ResolverConfig": ".v3.profile_models",
    "SchemaConfig": ".v3.profile_models",
    "ViewConfig": ".v3.profile_models",

    # the whole module
    "profile_models": ".v3",

    # from v3.interfaces
    "ISectionBuildStrategy": ".v3.interfaces",
    "ISchemaProcessor": ".v3.interfaces",
    "IViewAssembler": ".v3.interfaces",

    # from v3.section_build_strategy
    "DefaultSectionBuildStrategy": ".v3.section_build_strategy",

    # from v3.schema_processor
    "DefaultSchemaProcessor": ".v3.schema_processor",

    # from v3.view_assembler
    "DefaultViewAssembler": ".v3.view_assembler",
}

# 2. TYPE_CHECKING block for static analysis and IDE autocompletion.
if TYPE_CHECKING:
    from .v3.profile_models import (
        ResponseProfile, SectionConfig, DataProviderConfig, DataSourceConfig,
        ResolverConfig, SchemaConfig, ViewConfig
    )
    from .v3.interfaces import (
        ISectionBuildStrategy, ISchemaProcessor, IViewAssembler
    )
    from .v3.section_build_strategy import DefaultSectionBuildStrategy
    from .v3.schema_processor import DefaultSchemaProcessor
    from .v3.view_assembler import DefaultViewAssembler

# 4. __all__ defines the public API.
__all__ = [
    "ResponseProfile", "SectionConfig", "DataProviderConfig", "DataSourceConfig",
    "ResolverConfig", "SchemaConfig", "ViewConfig",
    "ISectionBuildStrategy", "ISchemaProcessor", "IViewAssembler",
    "DefaultSectionBuildStrategy", "DefaultSchemaProcessor", "DefaultViewAssembler"
]

# 5. The dynamic __getattr__ function for lazy loading.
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
