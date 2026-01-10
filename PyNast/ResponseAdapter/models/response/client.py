"""
Refactored Client Response Models (client_response_refactored.py)

This module defines the new, type-safe, and unambiguous data models for
all client-facing responses, replacing the old `ClientViewResponse`.

This architecture is built on Pydantic's Discriminated Unions to
provide a rock-solid, explicit contract for the frontend, ensuring
that success and error states are handled separately and are 100%
type-safe.

It incorporates specialized error models (e.g., `DataOperationError`)
to provide rich, structured error details for a data analysis application,
as per our architectural design.
"""

from typing import Any, Dict, List, Optional, Union, Literal, Annotated
from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID, uuid4

# --- Assumed External Dependencies ---
# We assume DisplaySection is a valid Pydantic model imported from its
# correct location (e.g., PyNast.ResponseAdapter.sections.sections).

from ..views.base import DisplaySection
from .meta import ResponseMetadata

# --- Retained from Original Design ---





# --- 1. Client-Facing Error Hierarchy ---

class BaseClientError(BaseModel):
    """
    The new base for all structured client-facing errors.

    Contains common fields for support and tracing. This model is
    explicitly separate from the internal `ErrorDetails` to prevent
    leaking internal-only data (like class names or stack traces).
    """
    model_config = ConfigDict(extra='forbid')

    correlation_id: str = Field(
        ...,
        description="A unique ID for this request. Please provide this to support."
    )
    message: str = Field(
        ...,
        description="The human-readable error message to display to the user."
    )
    code: str = Field(
        ...,
        description="A public-facing, machine-readable error code (e.g., 'E-404')."
    )
    severity: Literal["ERROR", "WARN", "INFO"] = Field(
        default="ERROR",
        description="The severity of the error, used for UI hints."
    )

class GenericClientError(BaseClientError):
    """
    For standard application errors (e.g., 'Not Found', 'Permission Denied')
    that do not require specialized data fields.
    """
    error_kind: Literal["generic"] = "generic"

class DataOperationError(BaseClientError):
    """
    A specialized, strongly-typed error for data analysis applications.
    Provides rich context about a failed data manipulation, as requested.
    """
    error_kind: Literal["data_operation"] = "data_operation"
    operation: Optional[str] = Field(
        default=None,
        description="The data operation that failed (e.g., 'filter', 'aggregate')."
    )
    column_name: Optional[str] = Field(
        default=None,
        description="The specific column involved in the error, if applicable."
    )
    row_number: Optional[int] = Field(
        default=None,
        description="The specific row number involved in the error, if applicable."
    )

# --- 2. Discriminated Union of All Client Errors ---

ClientError = Annotated[
    Union[
        GenericClientError,
        DataOperationError
        # This is extensible. We can add 'ValidationError' etc. here later
        # without breaking existing clients.
    ],
    Field(discriminator="error_kind")
]
"""
A type-safe discriminated union of all possible *client-facing* errors.
Pydantic will select the correct model based on the 'error_kind' field.
"""

# --- 3. The New, Unambiguous Client Response Envelope ---

class BaseClientResponse(BaseModel):
    """
    The new base for all client responses, holding common data.
    This replaces the old, flat `ClientViewResponse`.
    """
    model_config = ConfigDict(extra='forbid')

    action_name: str = Field(
        ...,
        description="The name of the action that was executed."
    )
    metadata: ResponseMetadata = Field(
        ...,
        description="Standardized metadata (e.g., exec_time, api_version)."
    )

class ClientSuccessResponse(BaseClientResponse):
    """
    The unambiguous success response envelope.
    It MUST contain a 'display' list and CANNOT contain 'error'.
    """
    is_success: Literal[True] = True
    message: str = Field(
        ...,
        description="A human-readable success message."
    )
    display: Optional[List[DisplaySection]] = Field(
        default_factory=list, # type: ignore
        description="The ordered list of UI components to render."
    )

    def model_dump(
        self,
        *,
        mode: Literal["python", "json"] = "json",
        include: set[str] | None = None,
        exclude: set[str] | None = None,
        by_alias: bool = False,
        exclude_unset: bool = False,
        exclude_defaults: bool = False,
        exclude_none: bool = True,
    ) -> dict[str, Any]:
        """
        Serialize the response, forcing JSON-safe serialization of display sections.
        """

        # 1️⃣ Let Pydantic handle the base fields
        data = super().model_dump(
            mode=mode,
            include=include,
            exclude=exclude,
            by_alias=by_alias,
            exclude_unset=exclude_unset,
            exclude_defaults=exclude_defaults,
            exclude_none=exclude_none,
        )

        # 2️⃣ Defensive serialization of display sections
        if self.display:
            data["display"] = [
                section.model_dump(mode=mode)
                for section in self.display
            ]
        else:
            data["display"] = []

        return data


class ClientErrorResponse(BaseClientResponse):
    """
    The unambiguous error response envelope.
    It MUST contain an 'error' object and CANNOT contain 'display'.
    """
    is_success: Literal[False] = False
    error: ClientError = Field(
        ...,
        description="The structured, specialized error object."
    )

# --- 4. The Final Type for ALL Client-Facing Responses ---

ClientResponseUnion = Annotated[
    Union[ClientSuccessResponse, ClientErrorResponse],
    Field(discriminator="is_success")
]

type ClientResponse = ClientResponseUnion
"""
The single, unified, type-safe model for ALL client-facing responses.

The frontend will parse this object and branch its logic based on the
'is_success' flag, knowing that either 'display' or 'error' will
be present and fully validated.
"""
