"""
Response Factory Module (factory.py)

DEPRECATED: This module is now **redundant and obsolete**.

Its functionality has been fully replaced by the Pydantic discriminated
union models defined in `PyNast.services.resbuilder.models.client`.

The `ClientResponseUnion` (aliased as `ClientResponse`) and its
constituent `ClientSuccessResponse` and `ClientErrorResponse` models
now directly handle the structure and validation of client-facing responses.

The `ClientResponseFactory` below is retained for compatibility and
demonstration purposes, but its role is significantly diminished as
Pydantic's `TypeAdapter` and direct model instantiation are preferred.

**DO NOT USE THIS MODULE FOR NEW DEVELOPMENT.**



This module provides simple, stateless factories for constructing the new,
refactored, type-safe response envelopes.

Architecture:
-   This file REPLACES the old `ResponseBuilderFactory.py` and parts of
    `responses.py` (GenericResponseBuilder) and `client_response.py`
    (ClientResponseBuilder).
-   The complex, multi-step "Builder" pattern is no longer needed for
    internal and client responses because all specialization has been
    moved into strongly-typed Pydantic "Payload" and "Error" models.
-   These factories follow the "Simple Factory" pattern. Their sole
    responsibility is to wrap a pre-built payload or error object in the
    correct response envelope, handling boilerplate like timestamps and
    Pydantic validation.
-   These factories are intended to be used by higher-level orchestrators,
    such as the `MixResponseBuilder`.
"""

import logging
from typing import Any, Dict, List, Optional, Union, Literal, Annotated
from pydantic import BaseModel, Field, ValidationError, ConfigDict
from PyNast.ResponseAdapter.exc import ErrorDetails
from PyNast.ResponseAdapter.models.response.internal import InternalPayload, InternalSuccessResponse, InternalErrorResponse
from PyNast.ResponseAdapter.models.response.client import ClientError, ClientSuccessResponse, ClientErrorResponse
from PyNast.ResponseAdapter.models.response.meta import ResponseMetadata
from PyNast.ResponseAdapter.models.views.base import DisplaySection


# Get a logger for this module
logger = logging.getLogger(__name__)

# --- Custom Exception Class ---

class FactoryBuildError(ValueError):
    """
    Raised when a factory fails to build a response envelope.
    
    This typically wraps an underlying `pydantic.ValidationError`,
    preventing Pydantic's internal errors from leaking into business logic.
    """
    pass


# --- End of Placeholder Models ---


class InternalResponseFactory:
    """
    A Simple Factory for creating `InternalResponse` envelopes.
    
    This class replaces the entire `GenericResponseBuilder` hierarchy.
    Its methods are stateless and create fully validated Pydantic models
    from the given payloads or errors.
    """

    def create_success(
        self,
        payload: InternalPayload,
        metadata: Optional[Dict[str, Any]] = None
    ) -> InternalSuccessResponse:
        """
        Wraps a strongly-typed payload in an InternalSuccessResponse.
        
        Args:
            payload (InternalPayload): A fully-formed, strongly-typed
                payload model (e.g., AgentPayload, PipelinePayload).
            metadata (Optional[Dict[str, Any]]): Optional system-level
                metadata (e.g., trace_id) for the response envelope.
                
        Returns:
            InternalSuccessResponse: The complete and validated success response.
            
        Raises:
            FactoryBuildError: If Pydantic validation fails during
                response construction, wrapping the underlying ValidationError.
        """
        try:
            # Pydantic handles response_id and timestamp defaults
            return InternalSuccessResponse(
                payload=payload,
                metadata=metadata or {}
            )
        except ValidationError as e:
            logger.error(f"Failed to build InternalSuccessResponse: {e}")
            raise FactoryBuildError(
                f"Failed to build InternalSuccessResponse: {e}"
            ) from e

    def create_error(
        self,
        error_details: ErrorDetails,
        metadata: Optional[Dict[str, Any]] = None
    ) -> InternalErrorResponse:
        """
        Wraps a structured error object in an InternalErrorResponse.
        
        Args:
            error_details (ErrorDetails): A fully-formed ErrorDetails model.
                This is typically generated from a ResponseException.
            metadata (Optional[Dict[str, Any]]): Optional system-level
                metadata (e.g., trace_id) for the response envelope.
                
        Returns:
            InternalErrorResponse: The complete and validated error response.
            
        Raises:
            FactoryBuildError: If Pydantic validation fails during
                response construction, wrapping the underlying ValidationError.
        """
        try:
            # Pydantic handles response_id and timestamp defaults
            return InternalErrorResponse(
                error=error_details,
                metadata=metadata or {}
            )
        except ValidationError as e:
            logger.error(f"Failed to build InternalErrorResponse: {e}")
            raise FactoryBuildError(
                f"Failed to build InternalErrorResponse: {e}"
            ) from e


class ClientResponseFactory:
    """
    A Simple Factory for creating `ClientResponseUnion` envelopes.
    
    This class replaces the old `ClientResponseBuilder`.
    Its methods are stateless and create the final, validated Pydantic
    models that will be serialized to JSON for the frontend.
    """

    def create_success(
        self,
        action_name: str,
        message: str,
        metadata: ResponseMetadata,
        display: Optional[List[DisplaySection]] = []
    ) -> ClientSuccessResponse:
        """
        Wraps a list of UI sections in a ClientSuccessResponse.
        
        Args:
            action_name (str): The name of the action that was executed.
            message (str): A human-readable success message for the client.
            display (List[DisplaySection]): The list of UI components
                (e.g., tables, charts) to be rendered.
            metadata (ResponseMetadata): The structured client-facing metadata.
            
        Returns:
            ClientSuccessResponse: The complete and validated success response.
            
        Raises:
            FactoryBuildError: If Pydantic validation fails during
                response construction, wrapping the underlying ValidationError.
        """
        try:
            return ClientSuccessResponse(
                action_name=action_name,
                message=message,
                display=display,
                metadata=metadata
            )
        except ValidationError as e:
            logger.error(f"Failed to build ClientSuccessResponse: {e}")
            raise FactoryBuildError(
                f"Failed to build ClientSuccessResponse: {e}"
            ) from e

    def create_error(
        self,
        action_name: str,
        error: ClientError,
        metadata: ResponseMetadata
    ) -> ClientErrorResponse:
        """
        Wraps a structured, client-safe error in a ClientErrorResponse.
        
        Args:
            action_name (str): The name of the action that was executed.
            error (ClientError): The structured, specialized error object
                (e.g., GenericClientError, DataOperationError).
            metadata (ResponseMetadata): The structured client-facing metadata.
                
        Returns:
            ClientErrorResponse: The complete and validated error response.
            
        Raises:
            FactoryBuildError: If Pydantic validation fails during
                response construction, wrapping the underlying ValidationError.
        """
        try:
            return ClientErrorResponse(
                action_name=action_name,
                error=error,
                metadata=metadata
            )
        except ValidationError as e:
            logger.error(f"Failed to build ClientErrorResponse: {e}")
            raise FactoryBuildError(
                f"Failed to build ClientErrorResponse: {e}"
            ) from e
