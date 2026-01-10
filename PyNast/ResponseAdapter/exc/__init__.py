"""
PyNast.ResponseAdapter.exc
~~~~~~~~~~~~~~~~~~~~~~~~~~

This package defines the unified exception hierarchy for the ResponseAdapter.

It exposes core exception classes and enumerations for standardized error
handling across the application.
"""

# Import core V3 exceptions and enums as aliases to maintain functionality attributes
from . import exc as exc
from . import exc_enum as enums

# Import all symbols from resbuilder_exceptions for now, as they are still in use
from .resbuilder_exceptions import *

__all__ = [
    # Core V3 Exception and Enum modules
    "exc",
    "enums",

    # Symbols from resbuilder_exceptions (imported via *)
    "ResponseException",
    "PermissionDenied",
    "NotFound",
    "ProjectNotFoundError",
    "InvalidValueError",
    "Conflict",
    "InternalError",
    "ProjectPermissionDeniedError",
    "ProjectManagerError",
    "ProjectServiceNotFound",
    "DataConsistencyError",
    "InvalidActiveComponentError",
    "ProjectIDNotFoundError",
    "ProjectValueError",
]
