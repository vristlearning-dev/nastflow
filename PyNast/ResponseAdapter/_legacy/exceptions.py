"""
.. deprecated:: 3.0
    This entire module is **OBSOLETE** and will be removed in a future version.
    All exception handling has been migrated to the new V3 Hybrid Marker/Factory
    Pattern.

    Please use the new system located at:
    - `PyNast.ResponseAdapter.exc.exc` (for exception classes)
    - `PyNast.ResponseAdapter.exc.exc_enum` (for error code enums)

Custom Exception Definitions for the Application

This module defines a hierarchy of custom exception classes used throughout the
application, particularly within the response processing and registry systems.
Using specific exception types provides more granular error handling,
improves debuggability, and allows for more targeted recovery strategies
in calling code.
"""

import uuid
from typing import Any, Dict, Optional, List
from PyNast.ResponseAdapter.exc import ResponseException


class ResponseAdapterError(ResponseException):
    """
    A specific, controlled exception for unexpected errors within the
    ResponseAdapter engine itself. This is the new base class for
    adapter-specific errors.

        This helps distinguish "Adapter System Failures" from general
    "Application Domain Failures" (like ProjectNotFoundError).
    """
    # This class is now the new "marker" for grouping.
    DEFAULT_CODE_PREFIX = "ADAPTER"

    def __init__(
        self,
        message: str,
        *,
        component_name: Optional[str] = None,
        original_exception: Optional[Exception] = None,
        correlation_id: Optional[str] = None,
        **kwargs: Any
    ):
        # Set defaults if not provided by a subclass
        default_code = f"{self.DEFAULT_CODE_PREFIX}_{component_name.upper()}_UNEXPECTED_ERROR" if component_name else "ERR_ADAPTER_UNEXPECTED"
        kwargs.setdefault("code", default_code)
        
        details = kwargs.pop("details", {})
        details["component"] = component_name
        if original_exception:
            details["original_error"] = original_exception
        
        super().__init__(
            message=f"ResponseAdapter failed in {component_name or 'unknown component'}: {message}",
            details=details,
            severity=kwargs.pop("severity", "ERROR"),
            correlation_id=correlation_id,
            **kwargs
        )


#============================ RESPONSE PROFILE ERROR =============================== #
class ProfileNotFoundError(ResponseException):
    """
    A specific, controlled exception for when a ResponseProfile is not found.
    This is a configuration or request error.
    """
    def __init__(
        self,
        profile_name: str,
        correlation_id: Optional[str] = None
    ):
        super().__init__(
            message=f"The response profile '{profile_name}' could not be found.",
            code="PROFILE_NOT_FOUND",
            details={"profile_name": profile_name},
            severity="WARN", # This is a configuration/request warning
            correlation_id=correlation_id
        )

class InvalidProfileDefinitionError(ResponseException):
    """
    A specific, controlled exception for when a ResponseProfile is malformed.
    This is a critical configuration error.
    """
    def __init__(
        self,
        profile_name: str,
        validation_errors: List[Dict[str, Any]],
        correlation_id: Optional[str] = None
    ):
        super().__init__(
            message=f"The response profile '{profile_name}' is malformed and failed validation.",
            code="PROFILE_INVALID_DEFINITION",
            details={"profile_name": profile_name, "validation_errors": validation_errors},
            severity="CRITICAL", # This is a server configuration bug
            correlation_id=correlation_id
        )
# ================================================================================ #

# DEPRECATED : This exception is deprecated and replaced by ResponseAdapterError
class ClientViewAdapterError(ResponseException):
    """
    Base exception for errors in CommandResponseViewAdapter.
    Can wrap an original exception for unexpected system errors.
    """

    def __init__(self, message: str, original_exception: Optional[Exception] = None, **kwargs: Any):
        super().__init__(message, **kwargs)
        if original_exception:
            self.details['original_exception'] = str(original_exception)



# NOTE: Updated for v2 architecture
class ProfileConfigurationError(ResponseAdapterError):
    """
    Raised when the response profile itself or its essential keys are missing/invalid.
    Follows the new "dumb subclass" rule.
    """

    def __init__(
        self, 
        message: str, 
        *,
        profile_name: Optional[str] = None,
        invalid_value: Any = None,
        **kwargs: Any
    ):
        # 1. Prepare data
        details = kwargs.pop("details", {})
        details["profile_name"] = profile_name
        details["invalid_value"] = str(invalid_value) # Ensure serializable
        
        # 2. Set defaults
        kwargs.setdefault("code", "ERR_PROFILE_CONFIG")

        # 3. Call super()
        super().__init__(
            message=message,
            component_name="ProfileConfiguration",
            details=details,
            **kwargs
        )


class SectionConfigurationError(ClientViewAdapterError):
    """
    Raised when a specific section's configuration or properties are missing/invalid.
    Contains details about the problematic section and its configuration.
    """

    def __init__(self, message: str, profile_name: Optional[str] = None,
                 section_name: Optional[str] = None, property_key: Optional[str] = None,
                 invalid_value: Any = None, **kwargs: Any):
        details = {
            "profile_name": profile_name,
            "section_name": section_name,
            "property_key": property_key,
            "invalid_value": invalid_value
        }
        details = {k: v for k, v in details.items() if v is not None}
        super().__init__(message, details=details, **kwargs)


# NOTE: Updated for v2 architecture
class SectionBuilderError(ResponseAdapterError):
    """
    Base exception for all SectionBuilder errors.
    Follows the new "dumb subclass" rule.
    """

    def __init__(
        self,
        message: str,
        *,
        section_name: Optional[str] = None,
        builder_class_name: Optional[str] = None,
        original_exception: Optional[Exception] = None,
        **kwargs: Any
    ):
        # 1. Prepare data
        details = kwargs.pop("details", {})
        details["section_name"] = section_name
        details["builder_class_name"] = builder_class_name
        if original_exception:
            details["original_error"] = f"{type(original_exception).__name__}: {original_exception}"

        # 2. Set defaults
        kwargs.setdefault("code", "ERR_SECTION_BUILDER")

        # 3. Call super()
        super().__init__(
            message=message,
            component_name=builder_class_name or "SectionBuilder",
            details=details,
            **kwargs
        )


class InvalidSchemaConfigError(SectionBuilderError):
    """
    Raised when the schema configuration is invalid or missing critical fields.

    This error indicates a problem with the foundational configuration of a
    section, preventing the builder from even starting its work. The `details`
    dictionary is particularly useful here for specifying which part of the
    configuration is invalid (e.g., `{"config_key": "schema_id", "reason": "missing"}`).
    """

    def __init__(self, message: Optional[str] = None, *, details: Optional[Dict[str, Any]] = None, **kwargs):
        _message = message if message is not None else "The schema configuration is invalid or missing."
        child_kwargs = {
            "code": "ERR_SCHEMA_CONFIG_INVALID",
            "details": details if details is not None else {},
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )

# NOTE: Updated for v2 architecture
class TransformationError(SectionBuilderError):
    """
    Raised when an error occurs during data transformation.

    This exception is triggered when a transformer plugin fails to process
    the input data correctly. It follows the new "dumb subclass" rule.
    """

    def __init__(
        self, 
        message: str, 
        *, 
        transformer_name: Optional[str] = None,
        original_exception: Optional[Exception] = None,
        **kwargs: Any
    ):
        # 1. Prepare data
        details = kwargs.pop("details", {})
        details["transformer_name"] = transformer_name
        # Note: original_exception is handled by SectionBuilderError's __init__

        # 2. Set defaults
        kwargs.setdefault("code", "ERR_TRANSFORMATION_FAILURE")
        kwargs.setdefault("severity", "ERROR")

        # 3. Call super()
        super().__init__(
            message=message,
            details=details,
            original_exception=original_exception,
            **kwargs
        )


class SchemaBuildError(SectionBuilderError):
    """
    Raised when there is an error building the final schema object.

    This exception typically indicates that the transformed data, even if
    valid on its own, does not conform to the final structure required by
    the response object's Pydantic model. This could be due to a mismatch
    in data keys or an overall structural incompatibility.
    """

    def __init__(self, message: Optional[str] = None, *, details: Optional[Dict[str, Any]] = None, **kwargs):
        _message = message if message is not None else "Failed to build the final schema object."
        child_kwargs = {
            "code": "ERR_SCHEMA_BUILD_FAILURE",
            "details": details if details is not None else {},
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )


class InvalidDataFormatError(SectionBuilderError):
    """
    Raised when data from a resolver or transformer is in an unexpected format.

    This exception is used for explicit type and structural checks within
    the builder's logic. Unlike a `TransformationError`, which is for
    failures *within* a transformer, this error is for failures *after* a
    component has returned, indicating the output itself is invalid.
    """

    def __init__(self, message: Optional[str] = None, *, details: Optional[Dict[str, Any]] = None, **kwargs):
        _message = message if message is not None else "The data is in an unexpected format."
        child_kwargs = {
            "code": "ERR_DATA_FORMAT_INVALID",
            "details": details if details is not None else {},
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )

# FIXME: This error need 
class PydanticValidationError(SectionBuilderError):
    """
    Raised specifically for Pydantic validation failures.

    This is a wrapper exception that standardizes `pydantic.ValidationError`
    into the `ResponseException` hierarchy. By wrapping the original error,
    it allows for specific, structured handling while preserving the original
    traceback and details for debugging.
    """

    def __init__(self, message: Optional[str] = None, *, original: Optional[Exception] = None, details: Optional[Dict[str, Any]] = None, **kwargs):
        _message = message if message is not None else "Pydantic validation failed."
        child_kwargs = {
            "code": "ERR_PYDANTIC_VALIDATION",
            "details": details if details is not None else {},
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )
        self.original = original

# NOTE: Updated for v2 architecture
class RegistryError(ResponseAdapterError):
    """
    Base exception for errors occurring within any registry.
    Follows the new "dumb subclass" rule.
    """

    def __init__(self, message: str, component_name: str, **kwargs: Any):
        # 1. Prepare data
        details = kwargs.pop("details", {})
        details["component_name"] = component_name
        
        # 2. Set defaults
        kwargs.setdefault("code", "ERR_REGISTRY")
        
        # 3. Call super()
        super().__init__(
            message=message,
            component_name=component_name,
            details=details,
            **kwargs
        )


class ResponseProfileAlreadyRegisteredError(RegistryError):
    """Raised when attempting to register a ResponseProfile with a name that is already in use."""

    def __init__(self, component_name: str, **kwargs: Any):
        message = f"Response profile '{component_name}' is already registered."
        child_kwargs = {
            "message": message,
            "component_name": component_name,
            "code": "REGISTRY_PROFILE_ALREADY_EXISTS"
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(**resolved_kwargs)


class ResponseProfileNotFoundError(RegistryError):
    """Raised when attempting to retrieve a ResponseProfile that is not registered."""

    def __init__(self, component_name: str, **kwargs: Any):
        message = f"No response profile registered for '{component_name}'."
        child_kwargs = {
            "message": message,
            "component_name": component_name,
            "code": "REGISTRY_PROFILE_NOT_FOUND"
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(**resolved_kwargs)


class DisplaySectionBuilderAlreadyRegisteredError(RegistryError):
    """Raised when attempting to register a DisplaySectionBuilder with a name that is already in use."""

    def __init__(self, component_name: str, **kwargs: Any):
        message = f"Display section builder '{component_name}' is already registered."
        child_kwargs = {
            "message": message,
            "component_name": component_name,
            "code": "REGISTRY_BUILDER_ALREADY_EXISTS"
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(**resolved_kwargs)


class DisplaySectionBuilderNotFoundError(RegistryError):
    """Raised when attempting to retrieve a DisplaySectionBuilder that is not registered."""

    def __init__(self, component_name: str, **kwargs: Any):
        message = f"No display section builder registered for '{component_name}'."
        child_kwargs = {
            "message": message,
            "component_name": component_name,
            "code": "REGISTRY_BUILDER_NOT_FOUND"
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(**resolved_kwargs)


class SchemaAlreadyRegisteredError(RegistryError):
    """Raised when attempting to register a Schema with a name that is already in use."""

    def __init__(self, component_name: str, **kwargs: Any):
        message = f"Schema '{component_name}' is already registered."
        child_kwargs = {
            "message": message,
            "component_name": component_name,
            "code": "REGISTRY_SCHEMA_ALREADY_EXISTS"
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(**resolved_kwargs)


# NOTE: refactored for v2 architecture.
class SchemaNotFoundError(RegistryError):
    """Raised when attempting to retrieve a Schema that is not registered."""

    def __init__(self, component_name: str, **kwargs: Any):
        message = f"No schema registered for '{component_name}'."
        code = "REGISTRY_SCHEMA_NOT_FOUND"
        super().__init__(
            message=message,
            component_name=component_name,
            code=code,
            **kwargs
        )


class SchemaCreationError(RegistryError):
    """Raised when there is an error during the dynamic creation of a Pydantic schema."""

    def __init__(self, component_name: str, original: Optional[Exception] = None, **kwargs: Any):
        message = f"Error creating schema for '{component_name}'."
        child_kwargs = {
            "message": message,
            "component_name": component_name,
            "code": "REGISTRY_SCHEMA_CREATION_FAILED"
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(**resolved_kwargs)

        if original:
            self.details['original_exception'] = str(original)



class ResponseIOTransformerAlreadyRegisteredError(RegistryError):
    """Raised when attempting to register a ResponseIOTransformer with a name that is already in use."""

    def __init__(self, component_name: str, **kwargs: Any):
        message = f"Response IO transformer '{component_name}' is already registered."
        child_kwargs = {
            "message": message,
            "component_name": component_name,
            "code": "REGISTRY_TRANSFORMER_ALREADY_EXISTS"
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(**resolved_kwargs)


class ResponseIOTransformerNotFoundError(RegistryError):
    """Raised when attempting to retrieve a ResponseIOTransformer that is not registered."""

    def __init__(self, component_name: str, **kwargs: Any):
        message = f"No response IO transformer registered for '{component_name}'."
        child_kwargs = {
            "message": message,
            "component_name": component_name,
            "code": "REGISTRY_TRANSFORMER_NOT_FOUND"
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(**resolved_kwargs)


class MissingDataFieldException(InvalidSchemaConfigError):
    """
    Raised when the required 'data_field' is missing from schema configuration
    or not found in the transformed data.
    """

    def __init__(self, message: Optional[str] = None, *, details: Optional[Dict[str, Any]] = None, **kwargs):
        _message = message if message is not None else "Required data field is missing or not found."
        child_kwargs = {
            "code": "ERR_MISSING_DATA_FIELD",
            "details": details if details is not None else {},
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )


class InvalidModelInstanceError(SectionBuilderError):
    """
    Raised when the data provided for schema creation is not a valid
    Django Model instance or QuerySet, or a QuerySet yields an invalid type.
    """

    def __init__(self, message: Optional[str] = None, *, details: Optional[Dict[str, Any]] = None, **kwargs):
        _message = message if message is not None else "Invalid Django Model instance or QuerySet provided."
        child_kwargs = {
            "code": "ERR_INVALID_MODEL_INSTANCE",
            "details": details if details is not None else {},
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )


class EmptyQuerySetError(SectionBuilderError):
    """
    Raised when a QuerySet is provided for schema creation but contains no instances.
    """

    def __init__(self, message: Optional[str] = None, *, details: Optional[Dict[str, Any]] = None, **kwargs):
        _message = message if message is not None else "QuerySet is empty and cannot be used for schema creation."
        child_kwargs = {
            "code": "ERR_EMPTY_QUERYSET",
            "details": details if details is not None else {},
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )


class SchemaTypeError(SchemaBuildError):
    """
    Raised when a retrieved schema from the registry is not of the expected type (e.g., not a ModelSchema).
    """

    def __init__(self, message: Optional[str] = None, *, details: Optional[Dict[str, Any]] = None, **kwargs):
        _message = message if message is not None else "Retrieved schema is not of the expected type."
        child_kwargs = {
            "code": "ERR_SCHEMA_TYPE_MISMATCH",
            "details": details if details is not None else {},
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )


# ======================== Extra Import ======================

# Define base exceptions for the ResponseAdapter package


class InvalidSectionTypeError(SectionBuilderError):
    """
    Raised when a section is not of the expected type (e.g., not a DisplaySection).
    """

    def __init__(self, message: Optional[str] = None, *, expected_type: Optional[str] = None, received_type: Optional[str] = None, details: Optional[Dict[str, Any]] = None, **kwargs):
        _message = message or f"Invalid section type. Expected '{expected_type}', but received '{received_type}'."
        child_kwargs = {
            "code": "ERR_INVALID_SECTION_TYPE",
            "details": details if details is not None else {},
            "expected_type": expected_type,
            "received_type": received_type,
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )


class SectionFactoryNotFoundError(SectionBuilderError):
    """
    Raised when a specified section factory is not found in the registry.
    """

    def __init__(self, message: Optional[str] = None, *, component_name: Optional[str] = None, details: Optional[Dict[str, Any]] = None, **kwargs):
        _message = message if message is not None else f"Section factory '{component_name}' not found."
        child_kwargs = {
            "code": "ERR_SECTION_FACTORY_NOT_FOUND",
            "details": details if details is not None else {},
            "component_name": component_name,
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )


# 
class DataTransformationError(SectionBuilderError):
    """
    Raised when a transformer fails to convert data to the expected format.
    """

    def __init__(self, message: Optional[str] = None, *, transformer_name: Optional[str] = None, details: Optional[Dict[str, Any]] = None, **kwargs):
        _message = message or f"Data transformation failed for transformer '{transformer_name}'."
        child_kwargs = {
            "code": "ERR_DATA_TRANSFORMATION_FAILURE",
            "details": details if details is not None else {},
            "transformer_name": transformer_name,
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )


class BuilderInitializationError(SectionBuilderError):
    """
    Raised when the SyncBuilder cannot be initialized or a required component is missing.
    """

    def __init__(self, message: Optional[str] = None, *, component_name: Optional[str] = None, details: Optional[Dict[str, Any]] = None, **kwargs):
        _message = message or f"Builder initialization failed. Missing or invalid component '{component_name}'."
        child_kwargs = {
            "code": "ERR_BUILDER_INIT_FAILURE",
            "details": details if details is not None else {},
            "component_name": component_name,
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )


# ==================== Schema-Specific Exceptions ====================

class InvalidSchemaDataError(SchemaBuildError):
    """
    Raised when data fails to validate against a Pydantic or Ninja schema.
    """

    def __init__(self, message: Optional[str] = None, *, schema_name: Optional[str] = None, validation_details: Optional[Any] = None, **kwargs):
        _message = message or f"Data failed schema validation for '{schema_name}'."
        child_kwargs = {
            "code": "ERR_INVALID_SCHEMA_DATA",
            "schema_name": schema_name,
            "validation_details": validation_details,
        }
        resolved_kwargs = self._resolve_kwargs(child_kwargs, **kwargs)
        super().__init__(
            message=_message,
            **resolved_kwargs
        )


# ==================== Resolver-Specific Exceptions ====================
# NOTE: all Resolver Specific aligned with v2 architecture
class ResolverConfigurationError(ProfileConfigurationError):
    """
    Raised when a resolver configuration is invalid or the resolver is not found.
    Follows the new "dumb subclass" rule.
    """

    def __init__(
        self, 
        message: str, 
        *, 
        resolver_name: Optional[str] = None, 
        **kwargs: Any
    ):
        # 1. Prepare data
        details = kwargs.pop("details", {})
        details["resolver_name"] = resolver_name

        # 2. Set defaults
        kwargs.setdefault("code", "ERR_RESOLVER_CONFIG")

        # 3. Call super()
        super().__init__(
            message=message,
            profile_name=kwargs.get("profile_name"), # Pass profile_name up
            details=details,
            **kwargs
        )

class DataSourceResolverAlreadyRegisteredError(RegistryError):
    """Raised when attempting to register a DataSourceResolver with a name that is already in use."""

    def __init__(self, component_name: str, **kwargs: Any):
        super().__init__(
            message=f"Data source resolver '{component_name}' is already registered.",
            component_name=component_name,
            code="REGISTRY_RESOLVER_ALREADY_EXISTS",
            **kwargs
        )

class DataSourceResolverNotFoundError(RegistryError):
    """Raised when attempting to retrieve a DataSourceResolver that is not registered."""

    def __init__(self, component_name: str, **kwargs: Any):
        super().__init__(
            message=f"No data source resolver registered for '{component_name}'.",
            component_name=component_name,
            code="REGISTRY_RESOLVER_NOT_FOUND",
            **kwargs
        )

class DataSourceResolutionError(SectionBuilderError):
    """
    Raised when an error occurs during data source resolution.
    Follows the new "dumb subclass" rule.
    """

    def __init__(
        self, 
        message: str, 
        *, 
        resolver_name: Optional[str] = None,
        original_exception: Optional[Exception] = None,
        **kwargs: Any
    ):
        # 1. Prepare data
        details = kwargs.pop("details", {})
        details["resolver_name"] = resolver_name
        # Note: original_exception is handled by SectionBuilderError's __init__

        # 2. Set defaults
        kwargs.setdefault("code", "ERR_DATA_SOURCE_RESOLUTION_FAILURE")

        # 3. Call super()
        super().__init__(
            message=message,
            details=details,
            original_exception=original_exception,
            **kwargs
        )


class TypeValidationFailure(ResponseException):
    """
    Raised when data fails a type validation check within the V2 pipeline.
    This is a specific, controlled exception for type mismatches or malformed data
    that does not conform to the expected `consumes` or `produces` contracts.
    """

    def __init__(
        self,
        message: str,
        *,
        expected_type: Optional[str] = None,
        received_type: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        original_exception: Optional[Exception] = None,
        **kwargs: Any
    ):
        _details = details if details is not None else {}
        _details["expected_type"] = expected_type
        _details["received_type"] = received_type

        super().__init__(
            message=message,
            code="ERR_TYPE_VALIDATION_FAILURE",
            details=_details,
            severity="ERROR",
            original_exception=original_exception,
            **kwargs
        )
