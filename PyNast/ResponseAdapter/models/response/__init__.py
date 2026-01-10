"""
PyNast.ResponseAdapter.models.response
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

This package contains the Pydantic models for the response envelopes,
both for internal processing and for client-facing serialization.

It uses a fully dynamic, lazy-loading mechanism to prevent circular
imports and improve startup performance.
"""
import importlib
from typing import TYPE_CHECKING

# 1. Define a map of all lazily-loaded attributes to their modules.
_LAZY_LOAD_MAP = {
    # from .client
    "ClientSuccessResponse": ".client",
    "ClientErrorResponse": ".client",
    "ClientResponseUnion": ".client",
    "ClientResponse": ".client",
    "ClientError": ".client",
    "GenericClientError": ".client",
    "DataOperationError": ".client",

    # from .internal
    "InternalSuccessResponse": ".internal",
    "InternalErrorResponse": ".internal",
    "InternalResponse": ".internal",
    "InternalPayload": ".internal",
    "ErrorDetails": ".internal",
    "GenericPayload": ".internal",
    "AgentPayload": ".internal",
    "PipelinePayload": ".internal",
    "SessionPayload": ".internal",
    "ProjectPayload": ".internal",

    # from .mixres
    "MixResponse": ".mixres",
    "MixResponseValidationError": ".mixres",

    # from .meta
    "ResponseMetadata": ".meta",
}

# 2. TYPE_CHECKING block for static analysis and IDE autocompletion.
if TYPE_CHECKING:
    from .client import (
        ClientSuccessResponse, ClientErrorResponse, ClientResponseUnion,
        ClientResponse, ClientError, GenericClientError, DataOperationError
    )
    from .internal import (
        InternalSuccessResponse, InternalErrorResponse, InternalResponse,
        InternalPayload, ErrorDetails, GenericPayload, AgentPayload,
        PipelinePayload, SessionPayload, ProjectPayload
    )
    from .mixres import MixResponse, MixResponseValidationError
    from .meta import ResponseMetadata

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