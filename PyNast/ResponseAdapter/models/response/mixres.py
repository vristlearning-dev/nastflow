"""
MixResponse Module (mixres.py) - Refactored

This module provides the final, top-level Pydantic v2 wrapper model
for the entire response generation system.

Architecture:
-   This REPLACES the old plain-Python `MixResponse` class.
-   It acts as a simple, immutable container for the two main,
    refactored response types:
    1.  `InternalResponse`: The new, type-safe internal server response.
    2.  `ClientResponseUnion`: The new, type-safe client-facing response.
-   By being a Pydantic model, it provides automatic, deep validation
    and robust serialization (e.g., `.model_dump_json()`) for the
    entire nested response structure.
"""
from __future__ import annotations
import logging
from typing import Any, Dict, List, Optional, Union, Literal, Annotated
from pydantic import (
    BaseModel, Field, ConfigDict, ValidationError, field_validator
)

from pydantic_core import ErrorDetails as PydanticErrorDetails

from PyNast.ResponseAdapter.exc import ErrorDetails
from .internal import InternalPayload, InternalSuccessResponse, InternalErrorResponse, InternalResponse
from .client import DisplaySection, ResponseMetadata, ClientSuccessResponse, ClientErrorResponse, ClientError, ClientResponseUnion




# Get a logger for this module
logger = logging.getLogger(__name__)

# --- Custom Exception Class ---



class MixResponseValidationError(Exception):
    """
    Domain-specific wrapper for Pydantic ValidationError
    raised during MixResponse model construction.

    Keeps a reference to the original ValidationError
    and provides structured access for debugging,
    logging, and test assertions.
    """

    def __init__(self, message: str, original: ValidationError):
        super().__init__(message)
        self._pydantic_original_error = original

    @property
    def errors(self) -> list[PydanticErrorDetails]:
        """Expose structured Pydantic errors."""
        return self._pydantic_original_error.errors()

    @property
    def json(self) -> str:
        """Expose serialized error JSON for logging."""
        return self._pydantic_original_error.json(indent=2)

    def __str__(self) -> str:
        """Clean string for logs or console output."""
        return f"{super().__str__()} (wrapped {self._pydantic_original_error.__class__.__name__})"




class MixResponse(BaseModel):
    """
    A Pydantic v2 model that wraps the final internal response
    and the final client-facing response.
    
    This is the final, immutable output of the entire response
    generation system, intended to be returned by the
    `MixResponseBuilder`.
    
    It provides deep validation and serialization via Pydantic.
    """

    # --- Configuration ---
    model_config = ConfigDict(
        frozen=True,                   # Immutable (production-ready)
        extra="forbid",                # No extra fields allowed
        arbitrary_types_allowed=True   # Required for Pydantic Unions
    )

    # --- Fields ---
    
    internal_response: InternalResponse = Field(
        ...,
        description="The complete, type-safe internal response."
    )
    
    client_response: ClientResponseUnion = Field(
        ...,
        description="The complete, type-safe client-facing response."
    )

    # --- Dunder Methods ---

    def __init__(self, **data: Any):
        """
        Custom initializer to wrap Pydantic's validation.
        
        This catches the generic `ValidationError` and re-raises it
        as our specific `MixResponseValidationError` for cleaner
        error handling at the application layer.
        
        Raises:
            MixResponseValidationError: If the provided data fails
                to validate against the model's schema.
        """
        try:
            # Standard Pydantic model initialization and validation
            super().__init__(**data)
        except ValidationError as e:
            # Log the detailed Pydantic error
            logger.error(
                f"MixResponse validation failed: {e}",
                exc_info=True
            )
            # Re-raise as our custom, non-generic exception
            raise MixResponseValidationError(
                f"Failed to build the final MixResponse. {e}",e)

    def __repr__(self) -> str:
        """
        Provides a concise, unambiguous string representation for debugging.
        
        Example:
            <MixResponse internal_success=True client_success=True>
        """
        try:
            # Access attributes directly (no more _internal_response)
            internal_ok = self.internal_response.is_success
            client_ok = self.client_response.is_success
            return f"<MixResponse internal_success={internal_ok} client_success={client_ok}>"
        except AttributeError:
            # Fallback for a partially initialized object during debugging
            return "<MixResponse (partially_formed)>"

    def __str__(self) -> str:
        """
        Provides a clean, human-readable string representation for logging.
        
        Example:
            "MixResponse (Internal: SUCCESS, Client: ERROR)"
        """
        internal_str = "SUCCESS" if self.internal_response.is_success else "ERROR"
        client_str = "SUCCESS" if self.client_response.is_success else "ERROR"
        return f"MixResponse (Internal: {internal_str}, Client: {client_str})"

    # --- Deprecated Methods (for documentation) ---
    
    # Note: `to_dict()` and `to_json()` are no longer needed.
    # Use `.model_dump()` and `.model_dump_json()` provided by Pydantic.
