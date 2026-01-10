"""
PyNast.ResponseAdapter.models
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

This package defines the Pydantic models for the ResponseAdapter.
It uses a fully dynamic, lazy-loading mechanism to ensure that models
(and their heavyweight dependencies like Django) are only imported when
explicitly requested, preventing circular import errors at startup.

All sub-package contents are exposed via this lazy-loading mechanism.
"""
import importlib
from typing import TYPE_CHECKING

# 1. Define a map of all lazily-loaded attributes to their modules.
_LAZY_LOAD_MAP = {
    # from .views.base
    "DisplaySection": ".views.base",
    "DisplaySectionValidationError": ".views.base",

    # from .views.cview
    "CardViewSection": ".views.cview",

    # from .views.unions
    "AnyDisplaySection": ".views.unions",

    # from .views.domain_cviews
    "TablesViewSection": ".views.domain_cviews",
    "PipelineViewSection": ".views.domain_cviews",
    "LayerViewSection": ".views.domain_cviews",
    "ProjectViewSection": ".views.domain_cviews",
    "ErrorViewSection": ".views.domain_cviews",
    "RecordViewSection": ".views.domain_cviews",

    # from .schemas.domain_schema
    # "ProjectDetailSchema": ".schemas.domain_schema",
    # "DocumentSchema": ".schemas.domain_schema",
    # "TableSchema": ".schemas.domain_schema",
    # "PipelineSchema": ".schemas.domain_schema",
    # "LayerSchema": ".schemas.domain_schema",
    # "ErrorSummarySchema": ".schemas.domain_schema",
    # "DataFrameTableSchema": ".schemas.domain_schema",

    # from .strategies.strategies
    "BaseSchemaStrategy": ".strategies.strategies",
    "PydanticSchemaStrategy": ".strategies.strategies",
    # "NinjaSchemaStrategy": ".strategies.strategies",

    # from .response.internal
    "ErrorDetails": ".response.internal",
    "InternalResponse": ".response.internal",
    "InternalSuccessResponse": ".response.internal",
    "InternalErrorResponse": ".response.internal",
    "GenericPayload": ".response.internal",

    # from .response.client
    "ClientResponse": ".response.client",
    "ClientSuccessResponse": ".response.client",
    "ClientErrorResponse": ".response.client",
    "GenericClientError": ".response.client",
    "DataOperationError": ".response.client",

    # from .response.meta
    "ResponseMetadata": ".response.meta",

    # from .response.mixres
    "MixResponse": ".response.mixres",
    "MixResponseValidationError": ".response.mixres",
}

# 2. TYPE_CHECKING block for static analysis and IDE autocompletion.
if TYPE_CHECKING:
    from .views.base import DisplaySection, DisplaySectionValidationError
    from .views.cview import CardViewSection
    from .views.unions import AnyDisplaySection
    from .views.domain_cviews import (
        TablesViewSection, PipelineViewSection, LayerViewSection,
        ProjectViewSection, ErrorViewSection, RecordViewSection
    )
    # from .schemas.domain_schema
    # from .schemas.domain_schema import (
    #     ProjectDetailSchema, DocumentSchema, TableSchema, PipelineSchema,
    #     LayerSchema, ErrorSummarySchema, DataFrameTableSchema
    # )
    from .strategies.strategies import (
        BaseSchemaStrategy, PydanticSchemaStrategy
    )
    # from .strategies.strategies import (
    #     BaseSchemaStrategy, PydanticSchemaStrategy, NinjaSchemaStrategy
    # )
    from .response.internal import (
        ErrorDetails, InternalResponse, InternalSuccessResponse,
        InternalErrorResponse, GenericPayload
    )
    from .response.client import (
        ClientResponse, ClientSuccessResponse, ClientErrorResponse,
        GenericClientError, DataOperationError
    )
    from .response.meta import ResponseMetadata
    from .response.mixres import MixResponse, MixResponseValidationError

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