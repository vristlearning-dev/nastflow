"""
Adapter Contract — ResponseAdapterContext (Concrete Proxy)
This module implements the concrete Proxy that adapts the new pipeline's
InternalResponse model to the legacy ResponseAdapter engine's expected
IAdapterInput contract.
Purpose
- Provide a single, small adapter object (ResponseAdapterContext) that
    encapsulates an InternalResponse and exposes the legacy accessor API
    required by the existing adapter machinery without changing that
    machinery.
- Allow the new response-building pipeline to evolve independently while
    reusing the mature legacy adapter engine.
Responsibilities
- Translate the new, structured InternalResponse and its variants
    (e.g., InternalSuccessResponse, ErrorDetails) into the flattened
    accessors and dictionaries expected by legacy builders and directors.
- Present a consistent interface for:
        - is_error() -> bool
        - get_error_data() -> Dict[str, Any]
        - message (property) -> str
        - metadata (property) -> Dict[str, Any]
        - internal_payload (property) -> Optional[InternalPayload]
- Encapsulate any conversion rules, defaulting behaviors, and merging
    semantics so the legacy codebase does not need to know about new
    models.
Design Notes
- Proxy Pattern: ResponseAdapterContext acts as a surrogate for
    InternalResponse. It implements IAdapterInput and delegates reads to
    the underlying InternalResponse while performing any required shape
    conversion.
- Error vs Success:
        - is_error() returns the inverse of InternalResponse.is_success.
        - get_error_data() returns a legacy-style dict only when an error
            is present; otherwise returns an empty dict.
- Message resolution:
        - For errors, the message is sourced from the error object.
        - For successes, the message is read from the InternalResponse.
- Metadata merging:
        - All canonical metadata is read from the InternalResponse.
        - Implementations can merge additional context metadata as needed
            (context metadata should override or augment payload metadata per
            strategy).
- Payload exposure:
        - internal_payload exposes the rich InternalPayload for components
            that are refactored to consume the new model directly (e.g.,
            DisplaySectionAssembler, PayloadResolver). It returns None for
            error responses.
Assumptions & Contracts
- The builder pipeline is responsible for constructing complete and
    consistent InternalResponse instances (populating metadata, payload,
    and error details correctly).
- ErrorDetails conforms to the expected fields used by legacy builders
    (code, message, error_type, severity).
- Consumers of this proxy (legacy adapter engine, directors, builders)
    rely only on the IAdapterInput contract. Any further evolution of the
    new models should be handled inside this module to keep legacy callers
    stable.
Usage (conceptual)
- Construct a ResponseAdapterContext with an InternalResponse produced
    by the new pipeline and pass it to the legacy adapter director/builder.
    The legacy engine will call the IAdapterInput methods/properties and
    receive data in the expected shape.
This docstring defines the intent and contract for the module implementing
the concrete Proxy adapter between the new Pydantic response models and
the legacy ResponseAdapter engine.

"""

import logging


from typing import Any, Dict, Optional
from glom import glom

# --- Imports from our New Pydantic Models ---
from PyNast.ResponseAdapter.models import (
    InternalResponse,
    InternalSuccessResponse, InternalErrorResponse,
    ErrorDetails
)

from PyNast.ResponseAdapter.models.response.internal import InternalPayload
# --- Imports from the New Pipeline ---
from PyNast.ResponseAdapter.profiles import SectionConfig

# --- Imports from the Legacy Adapter Engine ---
from PyNast.ResponseAdapter.adapter.interfaces import IAdapterInput

# Get a logger for this module
logger = logging.getLogger(__name__)


class ResponseAdapterContext(IAdapterInput):
    """
    This is the Proxy object for the entire request.
    
    It is initialized with the `InternalResponse` and implements the
    `IAdapterInput` contract. It serves as the global context and acts
    as a factory for the scoped `SectionContext` via a cached property.
    """
    def __init__(self, internal_response: InternalResponse):
        self._internal = internal_response
        self._data_sources = {"response": self._internal}
        self._section_ctx: Optional[SectionContext] = None
        


    @property
    def section_context(self) -> "SectionContext":
        """Provides a lazy-loaded, cached instance of the SectionContext."""
        if self._section_ctx is None:
            self._section_ctx = SectionContext(global_context=self)
        return self._section_ctx

    # --- V3 Methods ---
    def get_data_source(self, source_name: str) -> Any:
        """Retrieves a top-level data source from the registered sources."""
        if source_name not in self._data_sources:
            raise ValueError(f"Data source '{source_name}' is not registered in the global context.")
        return self._data_sources[source_name]

    def get_config_value(self, config_path: str) -> Any:
        """Global context does not have a local section config, so this is not supported."""
        raise NotImplementedError("get_config_value is not supported on the global ResponseAdapterContext.")

    # --- Legacy Methods ---
    def is_error(self) -> bool:
        return not self._internal.is_success

    def get_error_data(self) -> Dict[str, Any]:
        if self.is_error() and isinstance(self._internal, InternalErrorResponse):
            error = self._internal.error
            return {
                "status": "error",
                "code": error.code,
                "message": error.message,
                "error_type": error.error_type,
                "severity": error.severity
            }
        return {}

    @property
    def message(self) -> str:
        if self.is_error():
            assert isinstance(self._internal, InternalErrorResponse)
            return self._internal.error.message
        else:
            assert isinstance(self._internal, InternalSuccessResponse)
            return self._internal.message

    @property
    def metadata(self) -> Dict[str, Any]:
        return self._internal.metadata

    @property
    def internal_payload(self) -> Optional[InternalPayload]:
        if isinstance(self._internal, InternalSuccessResponse):
            return self._internal.payload
        return None

    @property
    def internal_response(self) -> Optional[InternalResponse]:
        return self._internal

class SectionContext:
    """
    A scoped, reusable context for a single section build. Implements IAdapterInput
    to act as a façade for the SectionBuilder, providing a stable API.
    """
    def __init__(self, global_context: IAdapterInput):
        self._global_context = global_context
        self._section_config: Optional[SectionConfig] = None
        self.internal_response: Optional[InternalResponse] = global_context.internal_response


    def set_config(self, section_config: SectionConfig) -> None:
        """Updates the context with the configuration for the current section build."""
        self._section_config = section_config

    # --- V3 Methods ---
    def get_data_source(self, source_name: str) -> Any:
        """Delegates data source lookup to the wrapped global context."""
        return self._global_context.get_data_source(source_name)

    def get_config_value(self, config_path: str) -> Any:
        """Retrieves a value from the local SectionConfig using a glom path."""
        if self._section_config is None:
            raise ValueError("SectionContext has not been configured. Call set_config() before use.")
        try:
            return glom(self._section_config, config_path)
        except Exception:
            return None

    # --- Legacy Method Implementations (Delegated) ---
    def is_error(self) -> bool:
        return self._global_context.is_error()

    def get_error_data(self) -> Dict[str, Any]:
        return self._global_context.get_error_data()

    @property
    def message(self) -> str:
        return self._global_context.message

    @property
    def metadata(self) -> Dict[str, Any]:
        return self._global_context.metadata

    @property
    def internal_payload(self) -> Optional[InternalPayload]:
        return self._global_context.internal_payload




