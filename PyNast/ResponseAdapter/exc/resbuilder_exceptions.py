"""
Refactored Exceptions Module (Hybrid Solution 3 + 2 Integration)

This module defines the structured exception hierarchy for the application,
integrating directly with the Pydantic `ErrorDetails` model from the
`internal_response` module.

Architecture (Hybrid Solution 3 + 2 Fallback):
1.  **Composition (Solution 3):** The base `ResponseException` class immediately
    attempts to construct and validate an `internal_response.ErrorDetails`
    Pydantic model instance upon its own initialization (`__init__`). This
    ensures that every controlled `ResponseException` carries a standardized,
    validated representation of its error state (`self.error_model`).
    Pydantic validation occurs at the point the exception is raised, providing
    early feedback on programming errors.
2.  **Adapter Fallback (Solution 2):** While not implemented *in this file*,
    this design relies on a separate `ExceptionAdapter` service (as discussed)
    to handle *unexpected* exceptions (standard Python errors, third-party errors)
    caught at application boundaries. That adapter will translate those generic
    exceptions into a failsafe `ErrorDetails` model. For known `ResponseException`
    types, the adapter can simply access the pre-built `exc.error_model`.

This approach provides early validation for known errors, decouples translation
logic for unexpected errors, and guarantees a consistent `ErrorDetails` structure
for the response pipeline.
"""

from typing import Any, Dict, Optional, List
import uuid
import logging

# --- Import Pydantic ErrorDetails model ---
from PyNast.ResponseAdapter.models import ErrorDetails

# Import Pydantic's validation error
from pydantic import ValidationError

logger = logging.getLogger(__name__)

# --- Base Structured Response Exception (Refactored for Composition) ---

class ResponseException(Exception):
    """
    Base exception class for all structured, API-level errors in the system.

    Refactored (Hybrid Solution 3):
    - **Composes** the Pydantic `ErrorDetails` model directly during initialization.
      Attempts to validate and build `self.error_model` immediately.
    - Provides access to the validated `ErrorDetails` model via `self.error_model`.
    - Includes robust handling for Pydantic validation failures *during init*,
      creating a failsafe `error_model` to prevent cascading failures.
    - Retains original arguments passed to `__init__` in `self.raw_args` for
      potential debugging or compatibility, but `self.error_model` is the
      canonical source of truth for response generation.
    """
    DEFAULT_SEVERITY: str = "ERROR"
    DEFAULT_CODE_PREFIX: str = "ERR" # Application-specific default prefix

    def __init__(
        self,
        # Core arguments mirroring ErrorDetails fields
        message: str,
        *, # Force subsequent arguments to be keyword-only for clarity
        code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        severity: Optional[str] = None,
        # Additional context fields often passed to ErrorDetails
        action_name: Optional[str] = None,
        action_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        # Allow extra kwargs but log if they are not used by ErrorDetails
        **kwargs: Any
    ):
        """
        Initializes the ResponseException and immediately constructs the
        composed `ErrorDetails` Pydantic model.

        Args:
            message (str): Human-readable error message. This is mandatory.
            code (Optional[str]): Machine-readable error code. If None, a default
                                  is generated based on the concrete exception class name.
            details (Optional[Dict[str, Any]]): Specific structured details dictionary.
                                                  Must be JSON-serializable.
            severity (Optional[str]): Severity level (e.g., "ERROR", "WARN", "CRITICAL").
                                      Defaults to `DEFAULT_SEVERITY`.
            action_name (Optional[str]): Name of the action/operation causing the error.
            action_id (Optional[str]): Specific ID of the action instance (e.g., job ID).
            correlation_id (Optional[str]): Unique ID for tracing the request flow.
                                            Auto-generates a UUID if None.
            metadata (Optional[Dict[str, Any]]): Arbitrary, JSON-serializable metadata dictionary.
                                                 This metadata is stored on the exception
                                                 but *not* passed into ErrorDetails.
            **kwargs: Catches any extra keyword arguments. Logs a warning if unused.
        """
        # 1. Call base Exception constructor FIRST for proper exception behavior
        super().__init__(message)

        # Explicitly set the message attribute for direct access
        self.message = message

        # 2. Store raw arguments and separate metadata
        self.raw_args = {
            "message": message, "code": code, "details": details, "severity": severity,
            "action_name": action_name, "action_id": action_id,
            "correlation_id": correlation_id, "metadata": metadata, **kwargs
        }
        # Store metadata separately, as it belongs on the envelope,
        # not the ErrorDetails model itself.
        self.metadata = metadata if metadata is not None else {}

        # 3. Prepare data dictionary for Pydantic ErrorDetails model construction
        effective_code = code if code else f"{self.DEFAULT_CODE_PREFIX}_{self.__class__.__name__.upper()}"
        effective_severity = severity if severity else self.DEFAULT_SEVERITY
        # Ensure correlation_id exists for tracing
        effective_correlation_id = correlation_id if correlation_id else str(uuid.uuid4().hex)

        error_data_for_pydantic = {
            "code": effective_code,
            "message": message, # Use the primary message argument
            "details": details if details is not None else {}, # Ensure details is a dict
            "severity": effective_severity,
            "action_name": action_name,
            "action_id": action_id,
            "error_type": self.__class__.__name__, # Always use the concrete exception class name
            "correlation_id": effective_correlation_id,
            "status": "error", # Standard status field for errors within ErrorDetails
            # **NOTE**: 'metadata' is *deliberately not* passed to ErrorDetails
        }

        # Filter out keys with None values before passing to Pydantic,
        # allowing Pydantic model's defaults (if any) to apply correctly.
        filtered_error_data = {k: v for k, v in error_data_for_pydantic.items() if v is not None}

        # Log unused kwargs passed via **kwargs as a potential issue
        if kwargs:
             logger.warning(
                 f"Unused keyword arguments passed to {self.__class__.__name__} init: {kwargs.keys()}. "
                 "These are not standard fields of ErrorDetails."
             )

        # 4. Attempt to construct and validate the ErrorDetails model
        try:
            # --- Pydantic Validation during Exception Creation ---
            # This is the core of the new solution
            self.error_model: ErrorDetails = ErrorDetails(**filtered_error_data)
            logger.debug(f"{self.__class__.__name__} successfully composed ErrorDetails: {self.error_model.code}")

        except ValidationError as e:
            # --- CRITICAL FAILURE: Programming Error Detected ---
            # This block executes if the data passed to __init__ (potentially from a subclass)
            # is fundamentally incompatible with the ErrorDetails Pydantic schema.
            # This indicates a bug in how the exception itself was raised.
            self.pydantic_validation_error = e # Store the error for debugging
            logger.critical(
                f"FATAL: Pydantic ValidationError during {self.__class__.__name__} initialization. "
                f"This signals a programming error in constructing the exception. "
                f"Attempted Data: {filtered_error_data}. Validation Errors: {e.errors()}",
                exc_info=True # Include stack trace for critical errors
            )
            # Create a minimal, failsafe ErrorDetails model to ensure self.error_model
            # always exists and the application doesn't crash further down the line.
            # This failsafe model clearly indicates the *original* construction failure.
            try:
                self.error_model = ErrorDetails(
                    code="EXCEPTION_INIT_VALIDATION_FAILURE",
                    message=(
                        f"Internal error: Failed to construct valid error details for "
                        f"{self.__class__.__name__}. See server logs for validation errors."
                    ),
                    error_type = self.__class__.__name__,
                    severity="CRITICAL",
                    correlation_id=effective_correlation_id, # Preserve correlation ID if possible
                    details={
                        "original_exception_type": self.__class__.__name__,
                        "original_message": message, # Include original message
                        "validation_errors": e.errors() # Include validation failure details
                        }
                )
            except Exception as failsafe_e:
                 # If even the failsafe fails (highly unlikely), log and set a placeholder
                 logger.critical(f"FATAL: Could not even create failsafe ErrorDetails! Error: {failsafe_e}", exc_info=True)
                 # Use a hardcoded dict as Pydantic model might be the issue
                 self.error_model = ErrorDetails(code="FAILSAFE_ERROR", message="Critical server error", 
                                                 error_type=f"FAILSAFE_ERROR-{failsafe_e.__class__.__name__}", 
                                                 severity="CRITICAL") 

        except Exception as unexpected_e:
             # Catch any other unexpected errors during Pydantic model creation
             self.unexpected_init_error = unexpected_e
             logger.critical(
                 f"FATAL: Unexpected error during ErrorDetails construction in {self.__class__.__name__} init: {unexpected_e}",
                 exc_info=True
             )
             # Create a generic failsafe ErrorDetails
             self.error_model = ErrorDetails(
                 code="EXCEPTION_INIT_UNEXPECTED",
                 message="An unexpected internal server error occurred during exception initialization.",
                 error_type=self.__class__.__name__,
                 severity="CRITICAL",
                 correlation_id=effective_correlation_id
             )

    def __str__(self) -> str:
        """Provides a clean, readable string for logging."""
        # Use the code and message from the (potentially failsafe) error model
        if isinstance(self.error_model, ErrorDetails):
            return f"[{self.error_model.code}:{self.error_model.error_type}] {self.error_model.message}"
        return f"[FAILSAFE_ERROR] {self.error_model.get('message', 'Unknown')}"


    def __repr__(self) -> str:
        """Provides a detailed, developer-focused representation."""
        if isinstance(self.error_model, ErrorDetails):
            return (
                f"{self.__class__.__name__}("
                f"message='{self.error_model.message}', "
                f"code='{self.error_model.code}', "
                f"severity='{self.error_model.severity}', "
                f"correlation_id='{self.error_model.correlation_id}')"
            )
        return f"{self.__class__.__name__}(FAILSAFE_MODEL: {self.error_model})"

    @property
    def details(self) -> Dict[str, Any]|None:
        return self.error_model.details
    
    
    def to_error_details_dict(self) -> Dict[str, Any]:
        """
        The explicit contract for the Response Pipeline.
        [cite: Gemini-Response System design.pdf, page 33]

        This method returns a dictionary representation of the *validated*
        `ErrorDetails` model that was composed during initialization.

        This dictionary is intended to be passed directly to
        `ResponseContextBuilder.with_error_status()`
        [cite: response_builder.py, line 354].

        Returns:
            A dictionary of all fields from the `ErrorDetails` model.
        """
        if isinstance(self.error_model, ErrorDetails):
            # .model_dump() is the Pydantic v2 method to get a dictionary.
            # We use exclude_none=True to filter out None values.
            return self.error_model.model_dump(exclude_none=True)
        
        # Failsafe for the case where self.error_model is a dict
        logger.warning(f"Returning failsafe dict from {self.__class__.__name__}")
        return self.error_model



# --- Custom Exception Classes (Refactored for Composition) ---
# Subclasses now primarily focus on setting the correct arguments for super().__init__,
# which handles the ErrorDetails composition and validation.

class PermissionDenied(ResponseException):
    """
    Exception raised for authorization failures (e.g., user lacks permissions).
    Maps to standard HTTP 403 Forbidden status.
    """
    DEFAULT_CODE = "AUTH_403"
    DEFAULT_SEVERITY = "ERROR" # Permissions errors are usually definite errors

    def __init__(
        self,
        action: str, # Specific context: What action was denied?
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any # Allow passing correlation_id, metadata, etc.
    ):
        """
        Initializes PermissionDenied.

        Args:
            action (str): The specific action that was denied (e.g., "read_project", "delete_user").
            message (Optional[str]): Overrides the default human-readable message.
            details (Optional[Dict[str, Any]]): Additional structured details about the denial.
            **kwargs: Passed up to ResponseException (e.g., `correlation_id`, `metadata`).
        """
        # Prepare arguments specifically for the ErrorDetails structure
        final_message = message if message else f"Permission denied to perform action: {action}."
        # Ensure 'action' is always included in details for this specific exception type
        final_details = {"action_denied": action, **(details or {})}

        # Call super().__init__ passing all arguments needed by ErrorDetails
        super().__init__(
            message=final_message,
            code=kwargs.pop('code', self.DEFAULT_CODE), # Use specific code
            details=final_details,
            severity=kwargs.pop('severity', self.DEFAULT_SEVERITY),
            # Default action_name in ErrorDetails to the denied action if not provided explicitly
            action_name=kwargs.pop('action_name', action),
            **kwargs # Pass remaining standard args (correlation_id, metadata, etc.)
        )

class NotFound(ResponseException):
    """
    Base exception for when a requested resource cannot be found.
    Typically maps to HTTP 404 Not Found status.
    """
    DEFAULT_CODE = "NOT_FOUND_404"
    DEFAULT_SEVERITY = "WARN" # Often a client error (requesting non-existent resource)

    def __init__(
        self,
        resource_type: str, # Specific context: What kind of resource? (e.g., "User", "Project")
        resource_id: Optional[Any] = None, # Specific context: Identifier of the resource
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any # Allow passing code, severity, correlation_id, etc.
    ):
        """
        Initializes NotFound.

        Args:
            resource_type (str): Description of the resource type not found.
            resource_id (Optional[Any]): The identifier used to look up the resource.
            message (Optional[str]): Overrides the default human-readable message.
            details (Optional[Dict[str, Any]]): Additional structured details.
            **kwargs: Passed up to ResponseException. Allows overriding `code` and `severity`.
        """
        # Construct a helpful default message
        default_msg = f"{resource_type}"
        if resource_id is not None: # Check explicitly for None, as ID could be 0
            default_msg += f" with identifier '{resource_id}'"
        default_msg += " not found."

        final_message = message if message else default_msg
        # Ensure resource context is always included in details
        final_details = {"resource_type": resource_type, **(details or {})}
        if resource_id is not None:
            # Convert ID to string for consistent serialization in details
            final_details["resource_id"] = str(resource_id)

        super().__init__(
            message=final_message,
            code=kwargs.pop('code', self.DEFAULT_CODE), # Allow specific codes if needed
            details=final_details,
            severity=kwargs.pop('severity', self.DEFAULT_SEVERITY), # Allow override (e.g., ERROR if critical)
            **kwargs # Pass correlation_id, metadata, etc.
        )

class ProjectNotFoundError(NotFound):
    """
    Specific exception for when a project cannot be found by its ID.
    Inherits context handling from NotFound but provides specific defaults.
    """
    DEFAULT_CODE = "PROJ_404" # More specific code
    DEFAULT_SEVERITY = "ERROR" # A missing project might be a server/data integrity issue

    def __init__(
        self,
        project_id: str, # Specific context required
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any
    ):
        """
        Initializes ProjectNotFoundError.

        Args:
            project_id (str): The ID of the project that was not found.
            message (Optional[str]): Overrides the default message.
            details (Optional[Dict[str, Any]]): Additional details.
            **kwargs: Passed up to NotFound/ResponseException.
        """
        super().__init__(
            resource_type="Project", # Set the resource type consistently
            resource_id=project_id, # Pass the specific identifier
            message=message, # Pass along optional overrides
            details=details,
            # Pass specific code and severity for this subclass
            code=kwargs.pop('code', self.DEFAULT_CODE),
            severity=kwargs.pop('severity', self.DEFAULT_SEVERITY),
            **kwargs # Pass remaining standard args
        )

# --- Add other specific NotFound variations similarly ---
# Example: FileNotFoundError(NotFound): ...
# Example: UserNotFoundError(NotFound): ...


class InvalidValueError(ResponseException):
    """
    Exception for invalid input values provided by the client/user.
    Typically maps to HTTP 400 Bad Request or 422 Unprocessable Entity.
    """
    DEFAULT_CODE = "INVALID_INPUT_400"
    DEFAULT_SEVERITY = "WARN" # Usually a client-side input issue

    def __init__(
        self,
        field: str, # Specific context: Which input field was invalid?
        reason: str, # Specific context: Why was it invalid?
        value: Optional[Any] = None, # Optional: The actual invalid value provided
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any
    ):
        """
        Initializes InvalidValueError.

        Args:
            field (str): The name of the input field with the invalid value.
            reason (str): A concise explanation of why the value is invalid.
            value (Optional[Any]): The actual invalid value received (use with caution - may contain sensitive info).
            message (Optional[str]): Overrides the default message.
            details (Optional[Dict[str, Any]]): Additional details.
            **kwargs: Passed up to ResponseException.
        """
        default_msg = f"Invalid value provided for field '{field}': {reason}."
        final_message = message if message else default_msg
        # Ensure field/reason context is always included
        final_details = {"field": field, "reason": reason, **(details or {})}
        if value is not None:
             # Be cautious about logging/returning raw user input
             try:
                 # Attempt to get a safe string representation
                 value_repr = repr(value)
                 if len(value_repr) > 100: # Limit length
                      value_repr = value_repr[:100] + '...'
                 final_details["invalid_value_provided (truncated)"] = value_repr
             except Exception:
                 final_details["invalid_value_provided (unrepresentable)"] = True

        super().__init__(
            message=final_message,
            code=kwargs.pop('code', self.DEFAULT_CODE),
            details=final_details,
            severity=kwargs.pop('severity', self.DEFAULT_SEVERITY),
            **kwargs
        )


class PyValidationError(InvalidValueError):
    """
    More specific type of InvalidValueError, often related to data validation rules.
    Can be used when Pydantic or other validation libraries raise issues.
    """
    DEFAULT_CODE = "VALIDATION_422" # Often maps to 422 Unprocessable Entity
    DEFAULT_SEVERITY = "WARN"

    def __init__(
        self,
        errors: List[Dict[str, Any]], # Specific context: List of validation errors (Pydantic format?)
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None, # Could contain broader context
        **kwargs: Any
    ):
        """
        Initializes ValidationError, often from Pydantic error details.

        Args:
            errors (List[Dict[str, Any]]): A list of dictionaries detailing the
                                           validation errors, often following Pydantic's
                                           error structure (e.g., `[{'loc': ..., 'msg': ..., 'type': ...}]`).
            message (Optional[str]): Overrides the default "Validation failed" message.
            details (Optional[Dict[str, Any]]): Additional context beyond the specific errors.
            **kwargs: Passed up to InvalidValueError/ResponseException.
        """
        # Create a summary message if none provided
        fields_involved = set(tuple(err.get('loc', ['unknown']))[0] for err in errors if err.get('loc'))
        field_str = f" for field(s): {', '.join(map(str, fields_involved))}" if fields_involved else ""
        default_msg = f"Input validation failed{field_str}."

        final_message = message if message else default_msg

        # The primary detail for this exception *is* the list of errors
        final_details = {"validation_errors": errors, **(details or {})}

        # Inherit from InvalidValueError but use the list of errors as the main detail
        # We need to provide 'field' and 'reason' for InvalidValueError's init,
        # so we can synthesize them or pass placeholder values.
        synthesized_field = str(fields_involved) if fields_involved else "input_data"
        synthesized_reason = f"{len(errors)} validation error(s) occurred. See details."

        super().__init__(
            field=synthesized_field, # Pass synthesized field
            reason=synthesized_reason, # Pass synthesized reason
            message=final_message,
            # Pass the validation errors within the 'details' arg of the base class
            details=final_details,
            code=kwargs.pop('code', self.DEFAULT_CODE),
            severity=kwargs.pop('severity', self.DEFAULT_SEVERITY),
            **kwargs
        )


class Conflict(ResponseException):
    """
    Exception raised due to a conflict with the current state of a resource.
    Typically maps to HTTP 409 Conflict. Example: trying to create a resource
    that already exists with a unique identifier.
    """
    DEFAULT_CODE = "CONFLICT_409"
    DEFAULT_SEVERITY = "WARN" # Often a client trying an operation at the wrong time

    def __init__(
        self,
        reason: str, # Specific context: Why is there a conflict?
        resource_details: Optional[Dict[str, Any]] = None, # Optional: Details about the conflicting resource
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any
    ):
        """
        Initializes Conflict.

        Args:
            reason (str): A concise explanation of the conflict.
            resource_details (Optional[Dict[str, Any]]): Information identifying the
                                                         conflicting resource (e.g., `{'type': 'User', 'id': '123'}`).
            message (Optional[str]): Overrides the default message.
            details (Optional[Dict[str, Any]]): Additional details about the conflict state.
            **kwargs: Passed up to ResponseException.
        """
        default_msg = f"Operation cannot be completed due to a conflict: {reason}."
        final_message = message if message else default_msg
        # Ensure reason is always included
        final_details = {"conflict_reason": reason, **(details or {})}
        if resource_details:
             final_details["conflicting_resource"] = resource_details

        super().__init__(
            message=final_message,
            code=kwargs.pop('code', self.DEFAULT_CODE),
            details=final_details,
            severity=kwargs.pop('severity', self.DEFAULT_SEVERITY),
            **kwargs
        )


class InternalError(ResponseException):
    """
    Generic exception for unexpected internal server errors (bugs, unhandled cases).
    Maps to HTTP 500 Internal Server Error. Use sparingly; prefer more specific
    exceptions when possible.
    """
    DEFAULT_CODE = "INTERNAL_500"
    DEFAULT_SEVERITY = "CRITICAL" # Internal errors are usually high severity

    def __init__(
        self,
        message: Optional[str] = None, # Allow specific internal error message if known
        details: Optional[Dict[str, Any]] = None, # Include internal context if safe
        original_exception: Optional[Exception] = None, # Optional: Link to the root cause
        **kwargs: Any
    ):
        """
        Initializes InternalError.

        Args:
            message (Optional[str]): A specific message, otherwise a generic one is used.
            details (Optional[Dict[str, Any]]): Internal context (use with caution).
            original_exception (Optional[Exception]): The underlying exception that was caught.
            **kwargs: Passed up to ResponseException.
        """
        # Ensure a generic message if none is provided
        final_message = message if message else "An unexpected internal server error occurred."
        final_details = details or {}
        if original_exception:
             # Include basic, safe info about the original exception
             final_details["original_exception_type"] = type(original_exception).__name__
             # Avoid including potentially sensitive args from the original exception
             # final_details["original_exception_message"] = str(original_exception)

        super().__init__(
            message=final_message,
            code=kwargs.pop('code', self.DEFAULT_CODE),
            details=final_details,
            severity=kwargs.pop('severity', self.DEFAULT_SEVERITY),
            **kwargs
        )

# --- Ensure all original custom exceptions from the file are refactored ---
# (Double-check against the original `exceptions.py` content provided previously)

class ProjectPermissionDeniedError(PermissionDenied): # Already inherits correctly
    """Specific permission error related to project access."""
    # Inherits code AUTH_403, severity ERROR from PermissionDenied
    def __init__(
        self,
        project_id: str, # Specific context
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any
    ):
        final_message = message if message else f"Access to project '{project_id}' is denied."
        # Ensure project_id is included in details
        final_details = {"project_id": project_id, **(details or {})}
        # Call PermissionDenied's init, providing the 'action' context
        super().__init__(
            action="project_access", # Specific action context
            message=final_message,
            details=final_details, # Pass combined details up
            **kwargs # Pass correlation_id, metadata etc.
        )

class ProjectManagerError(ResponseException): # Does not inherit from a more specific type
    """Base exception for errors originating from project management service operations."""
    DEFAULT_CODE = "PROJ_MGR_ERR"
    DEFAULT_SEVERITY = "ERROR"

    def __init__(
        self,
        project_id: str, # Specific context
        reason: str, # Specific context
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any
    ):
        final_message = message if message else f"Project manager operation failed for project '{project_id}': {reason}."
        final_details = {"project_id": project_id, "reason": reason, **(details or {})}
        super().__init__(
            message=final_message,
            code=kwargs.pop('code', self.DEFAULT_CODE),
            details=final_details,
            severity=kwargs.pop('severity', self.DEFAULT_SEVERITY),
            **kwargs
        )

class ProjectServiceNotFound(NotFound): # Already inherits correctly
    """Specific error for when a required project sub-service is missing."""
    DEFAULT_CODE = "SRVC_404"
    DEFAULT_SEVERITY = "CRITICAL" # Missing core service is usually critical

    def __init__(
        self,
        service_name: str, # Specific context
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any
    ):
        super().__init__(
            resource_type="Project Service", # Set resource type
            resource_id=service_name, # Use service name as ID here
            message=message,
            details=details,
            code=kwargs.pop('code', self.DEFAULT_CODE),
            severity=kwargs.pop('severity', self.DEFAULT_SEVERITY),
            **kwargs
        )

class DataConsistencyError(ResponseException): # Does not inherit
    """Exception raised when data consistency issues are detected."""
    DEFAULT_CODE = "DATA_CONSISTENCY_ERR"
    DEFAULT_SEVERITY = "ERROR" # Data corruption is serious

    def __init__(
        self,
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any
    ):
        final_message = message if message else "Data consistency error detected during operation."
        super().__init__(
            message=final_message,
            code=kwargs.pop('code', self.DEFAULT_CODE),
            details=details,
            severity=kwargs.pop('severity', self.DEFAULT_SEVERITY),
            **kwargs
        )


class InvalidActiveComponentError(ProjectManagerError): # Inherits from ProjectManagerError
    """Error setting an invalid active component (layer, table) for a project."""
    DEFAULT_CODE = "INVALID_ACTIVE_COMPONENT"
    # Inherits severity ERROR from ProjectManagerError

    def __init__(
        self,
        component_type: str, # Specific context
        component_id: str, # Specific context
        project_id: str, # Required context for this error
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any
    ):
        # Construct reason for the parent ProjectManagerError
        reason = f"Attempted to set invalid active {component_type} '{component_id}'"
        final_message = message if message else f"{reason} for project '{project_id}'."
        # Ensure all context is in details
        final_details = {
            "component_type": component_type,
            "component_id": component_id,
            **(details or {}) # Combine with any other details passed
        }
        # Call ProjectManagerError's init
        super().__init__(
            project_id=project_id,
            reason=reason,
            message=final_message,
            details=final_details,
            code=kwargs.pop('code', self.DEFAULT_CODE), # Use specific code
            # Allow severity override if needed, otherwise uses ProjectManagerError's default
            severity=kwargs.get('severity'), # Pass severity if provided
            **kwargs # Pass correlation_id, metadata, etc.
        )


class ProjectIDNotFoundError(NotFound): # Already inherits correctly
    """Specific error for project ID lookup failure."""
    DEFAULT_CODE = "PROJID_404"
    DEFAULT_SEVERITY = "ERROR" # Should generally exist if requested

    def __init__(
        self,
        project_id: str,
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any
    ):
        super().__init__(
            resource_type="ProjectID", # Or perhaps just "Project" if ID implies it
            resource_id=project_id,
            message=message,
            details=details,
            code=kwargs.pop('code', self.DEFAULT_CODE),
            severity=kwargs.pop('severity', self.DEFAULT_SEVERITY),
            **kwargs
        )

class ProjectValueError(InvalidValueError): # Already inherits correctly
    """Specific input validation error related to project operations."""
    DEFAULT_CODE = "PROJ_VAL_400"
    # Inherits severity WARN from InvalidValueError

    def __init__(
        self,
        field: str,
        reason: str,
        project_id: Optional[str] = None, # Optional context
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any
    ):
        final_message = message if message else f"Invalid project value for '{field}': {reason}."
        final_details = {"field": field, "reason": reason, **(details or {})}
        if project_id:
            final_details["project_id"] = project_id # Include project context if available

        super().__init__(
            field=field,
            reason=reason,
            message=final_message,
            details=final_details,
            code=kwargs.pop('code', self.DEFAULT_CODE),
            # Allow severity override if needed
            severity=kwargs.get('severity'),
            **kwargs
        )

# Ensure all original exceptions have been covered and refactored.

