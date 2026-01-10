"""
Internal Response Models Module (Replaces responses.py)

This module defines the new, type-safe, and decoupled data models for all
internal, server-side responses.

This architecture is built on two core principles:
1.  **Composition over Inheritance**: Instead of creating specialized child classes
    like `AgentResponse`, we use a single `InternalSuccessResponse` that
    contains a specialized, strongly-typed `InternalPayload`.
2.  **Discriminated Unions**: Pydantic's `Annotated` and `Literal` types are
    used to create a 100% type-safe contract. It is
    *impossible* at the type-system level to create a success response that
    contains an error, or an error response that contains a payload.

This design eliminates the `data: Dict[str, Any]` property bag, removes all
ambiguity, and decouples workflow logic (like `next_action`) from the
response model itself.
"""

import logging
from typing import Any, Dict, List, Optional, Union, Literal, Annotated
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from uuid import UUID, uuid4

logger = logging.getLogger(__name__)

# --- 1. Error Details Model ---

class ErrorDetails(BaseModel):
    """
    A robust, structured model for all error information.
    
    This schema is designed to be created directly from a `ResponseException`
    (from exceptions.py) to ensure consistent error reporting.
    """
    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra='forbid'
    )

    message: str = Field(
        ...,
        description="A human-readable message explaining the error."
    )
    code: str = Field(
        ...,
        description="A machine-readable, concise error code (e.g., 'AUTH_403')."
    )
    error_type: str = Field(
        ...,
        description="The class name of the exception (e.g., 'ProjectNotFoundError')."
    )
    severity: Literal["DEBUG", "INFO", "WARN", "ERROR", "CRITICAL"] = Field(
        default="ERROR",
        description="The severity level of the error."
    )
    action_name: Optional[str] = Field(
        default=None,
        description="The name of the action/command being executed when the error occurred."
    )
    correlation_id: str = Field(
        default_factory=lambda: uuid4().hex,
        description="Unique ID for tracing the request across systems."
    )
    details: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Specific, structured details about the error (e.g., {'field': 'name'})."
    )
    action_id: Optional[str] = Field(
        default=None,
        description="A unique ID for the specific action instance that caused the error."
    )

    # FIX: since this model is all about the error detail so we don't need this field any more.
    status: Literal["error"] = Field(
        default="error",
        description="Indicates the status of the response is an error."
    )

# --- 2. Specialized, Strongly-Typed Payloads ---

# class BasePayload(BaseModel):
#     """
#     A base model that contains common fields for all payloads.
    
#     """
#     message : Optional[str] = Field(None, description="A message that describes the payload.")

class GenericPayload(BaseModel):
    """
    A generic payload for simple data that does not require a specialized model.
    This replaces the old `data: Dict[str, Any]` for non-specific use cases,
    but in a more explicit way.
    """
    payload_type: Literal["generic"] = "generic"
    data: Dict[str, Any] = Field(
        default_factory=dict,
        description="The generic data payload."
    )

class DataFramePayload(BaseModel):
    """
    A specific payload for DataFrame-like data.
    """
    payload_type: Literal["dataframe"] = "dataframe"
    data: Any = Field(
        ...,
        description="The DataFrame or DataFrame-like object."
    )
    columns: Optional[List[str]] = Field(
        None,
        description="Optional list of column names."
    )
    index: Optional[List[Any]] = Field(
        None,
        description="Optional list of index values."
    )


class AgentPayload(BaseModel):
    """
    The specific, strongly-typed payload from an Agent operation.
    Replaces the old `AgentResponse` model.
    """
    payload_type: Literal["agent"] = "agent"
    prompt: str = Field(
        ...,
        description="The input prompt that was given to the agent."
    )
    generated_step: Dict[str, Any] = Field(
        default_factory=dict,
        description="The output (e.g., code, text) that the agent produced."
    )

class PipelinePayload(BaseModel):
    """
    The specific, strongly-typed payload from a Pipeline operation.
    Replaces the old `PipelineCommandResponse` model.
    """
    payload_type: Literal["pipeline"] = "pipeline"
    pipeline_config: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="The pipeline configuration associated with this response."
    )
    internal_notes: Optional[str] = Field(
        default=None,
        description="Internal debugging notes for the pipeline execution."
    )

class SessionPayload(BaseModel):
    """
    The specific, strongly-typed payload for session-related information.
    Replaces the old `SessionResponse` marker.
    """
    payload_type: Literal["session"] = "session"
    session_id: str = Field(
        ...,
        description="The unique identifier for the session."
    )
    active_project_id: Optional[str] = Field(
        default=None,
        description="The ID of the project currently active in this session."
    )
    user_id: Optional[str] = Field(
        default=None,
        description="The user associated with this session."
    )

class ProjectPayload(BaseModel):
    """
    The specific, strongly-typed payload for project-related information.
    Replaces the old `ProjectResponse` model.
    """
    payload_type: Literal["project"] = "project"
    project_id: str = Field(
        ...,
        description="The unique identifier for the project."
    )
    sections: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of project components (e.g., layers, tables, notebooks)."
    )
    active_section: Optional[Dict[str, str]] = Field(
        default_factory=dict,
        description="The currently active section or component within the project."
    )

    data: Any = Field(
        ...,
        description="The data associated with this project."
    )

# --- 3. Discriminated Union of All Payloads ---

InternalPayload = Annotated[
    Union[
        GenericPayload,
        AgentPayload,
        PipelinePayload,
        SessionPayload,
        ProjectPayload,
        DataFramePayload
    ],
    Field(discriminator="payload_type")
]
"""
A type-safe discriminated union of all possible *success* payloads.
Pydantic will automatically validate and select the correct model based on
the 'payload_type' field.
"""

#============================================================#
# --- 4. The New, Unified Response Envelope ---
#============================================================#

class BaseInternalResponse(BaseModel):
    """
    The new base model for ALL internal responses.
    
    Contains fields that are common to both success and error states,
    such as tracing IDs and timestamps.
    """
    # FIX: Added 'extra=forbid' to enforce strict validation.
    # This prevents an InternalSuccessResponse from containing an 'error'
    # field, and vice-versa.
    model_config = ConfigDict(
        validate_assignment=True,
        extra='forbid'
    )

    response_id: UUID = Field(
        default_factory=uuid4,
        description="A unique identifier for this specific response instance."
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="The UTC timestamp of when the response was generated."
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="A flexible field for system-level metadata (e.g., trace_id)."
    )

class InternalSuccessResponse(BaseInternalResponse):
    """
    The envelope for a successful operation.
    
    It is *impossible* for this model to contain an 'error' field.
    It *must* contain a valid, strongly-typed 'payload'.
    """
    is_success: Literal[True] = True
    message : Optional[str] = Field(None, description="A message that describes the payload.")
    payload: InternalPayload = Field(
        ...,
        description="The strongly-typed, variable payload of the successful response."
    )

class InternalErrorResponse(BaseInternalResponse):
    """
    The envelope for a failed operation.
    
    It is *impossible* for this model to contain a 'payload' field.
    It *must* contain a valid 'error' details object.
    """
    is_success: Literal[False] = False
    error: ErrorDetails = Field(
        ...,
        description="The structured, required details of the error that occurred."
    )

# --- 5. Final Discriminated Union for All Responses ---

InternalResponse = Annotated[
    Union[InternalSuccessResponse, InternalErrorResponse],
    Field(discriminator="is_success")
]
"""
The single, unified, type-safe model for ALL internal responses.

A service will now return `InternalResponse` (or a tuple like
`(InternalResponse, Optional[Action])` if workflow is needed). Pydantic
will ensure that the object is either a valid `InternalSuccessResponse`
or a valid `InternalErrorResponse` based on the 'is_success' flag.
"""
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger = logging.getLogger(__name__)
    import pytest
    from pydantic import ValidationError, TypeAdapter
    InternalResponseValidator = TypeAdapter(InternalResponse)

    payload_dict = {"payload_type": "generic", "data": {}}
    error_dict = {
                "code": "ERR", 
                "message": "Error", 
                "error_type": "TestError"
            }
    response_dict = {
                "is_success": True, 
                "payload": payload_dict, 
                "error": error_dict
            }
            
    with pytest.raises(ValidationError) as exc_info:
                # FIX: Use TypeAdapter
        InternalResponseValidator.validate_python(response_dict)

    print(exc_info.value.errors())










    
    