"""
Exception Adapter Service

Provides a centralized mechanism to translate arbitrary Python exceptions
into standardized ErrorDetails Pydantic models for the response pipeline.

Implements the Fallback part (Solution 2) of the Hybrid approach.
"""

import logging
from typing import Dict, Any

# --- Import our new Pydantic ErrorDetails model ---
# Adjust import path as needed
from PyNast.ResponseAdapter.exc import ErrorDetails, ResponseException


logger = logging.getLogger(__name__)

# --- Known 3rd Party Exception Example (Optional) ---
# from some_library import SpecificLibraryError

class ExceptionAdapter:
    """
    Translates various Python exceptions into ErrorDetails Pydantic models.

    Handles:
    - Known `ResponseException` subclasses (by accessing their pre-built `error_model`).
    - Specific known 3rd-party exceptions (optional).
    - Generic, unexpected `Exception` types (as a failsafe).
    """

    def translate(self, exc: Exception, correlation_id: str = "UNKNOWN") -> ErrorDetails:
        """
        Translates an exception into an ErrorDetails model.

        Args:
            exc: The exception instance that was caught.
            correlation_id: An optional correlation ID for tracing, used primarily
                            for unexpected errors where the exception itself
                            might not carry one.

        Returns:
            A validated ErrorDetails Pydantic model instance.
        """
        logger.debug(f"ExceptionAdapter attempting to translate exception: {type(exc).__name__}")

        # --- Handle Known ResponseExceptions (Primary Path) ---
        if isinstance(exc, ResponseException):
            # Solution 3 Integration: The exception already did the work!
            logger.debug(f"Handling known ResponseException: {exc.__class__.__name__}")
            # Access the pre-validated ErrorDetails model composed within the exception
            # Perform a basic check in case the init failed critically
            if hasattr(exc, 'error_model') and isinstance(exc.error_model, ErrorDetails):
                return exc.error_model
            else:
                 # This case should be rare if ResponseException init is robust
                 logger.error(f"ResponseException '{exc.__class__.__name__}' missing valid 'error_model'. Falling back.")
                 # Fall through to generic handler

        # --- Handle Specific Known 3rd Party Errors (Optional Extension) ---
        # Example:
        # elif isinstance(exc, SpecificLibraryError):
        #     logger.warning(f"Handling known 3rd party error: {exc}")
        #     return ErrorDetails(
        #         code="LIB_XYZ_ERROR",
        #         message=f"Error interacting with XYZ service: {exc.details}",
        #         severity="ERROR",
        #         correlation_id=correlation_id # Use provided ID
        #         # Add specific details if available and safe
        #     )

        # --- Failsafe for Generic/Unexpected Exceptions ---
        else:
            logger.critical(
                f"Handling unexpected generic exception: {type(exc).__name__}: {exc}",
                exc_info=True # Log stack trace for unexpected errors
            )
            # Create a minimal, safe ErrorDetails for internal server errors
            return ErrorDetails(
                code="INTERNAL_SERVER_ERROR_500",
                message="An unexpected internal server error occurred. Please contact support.",
                severity="CRITICAL",
                correlation_id=correlation_id, # Include trace ID
                details={
                    "exception_type": type(exc).__name__,
                    "exception_message": str(exc) # Include basic, safe info
                }
            )

# --- Example Usage (e.g., in Middleware or Main Handler) ---
# adapter = ExceptionAdapter()
# try:
#     # ... application code that might raise any exception ...
#     raise ValueError("Something unexpected went wrong")
# except Exception as e:
#     # Use the adapter to get a standardized ErrorDetails
#     correlation_id_from_request = "req-12345" # Get from request context
#     error_model = adapter.translate(e, correlation_id=correlation_id_from_request)
#
#     # Now use error_model with ResponseContextBuilder and the pipeline
#     error_dict = error_model.model_dump(exclude_none=True)
#     context = ResponseContextBuilder() \
#         .with_error_status(error_details=error_dict) \
#         .with_message(error_model.message) \
#         .with_metadata(correlation_id=error_model.correlation_id) \
#         .build()
#     # pipeline.execute(context) ...
