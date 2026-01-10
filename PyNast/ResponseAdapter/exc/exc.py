"""
Response Adapter V3 - Exception Raising System
==============================================

This module implements the "Hybrid Marker/Factory Pattern" for all exceptions
in the Response Adapter system. It provides a robust, scalable, and
developer-friendly way to raise and handle errors.

This file REPLACES the old `exc.py` module.

-------------------------------------------------------------------------------
Core Pattern: How to Use This Module
-------------------------------------------------------------------------------

This module separates the "Raising" of an error from the "Catching" of it.
```py
***
1. TO RAISE AN ERROR (Use the Factory):
***
You should NEVER instantiate an exception class directly. Always use the
`.create()` factory method on the appropriate base class.

This pattern is safer, cleaner, and automatically provides default messages.

    from . import exceptions_v3 as app_exc
    from . import exceptions_enum as enums

    def some_function(profile_name):
        
        # 1. Provide a code and a custom message
        raise app_exc.ProfileConfigError.create(
            code=enums.ProfileConfigCode.SECTION_CONFIG_INVALID,
            message=f"Section 'details' in profile '{profile_name}' is invalid.",
            profile_name=profile_name
        )

        # 2. Provide a code and use the DEFAULT message
        #    (The `message` parameter is optional)
        raise app_exc.RegistryError.create(
            code=enums.RegistryCode.ITEM_NOT_FOUND,
            details={"item_name": "MyBuilder", "registry": "BuilderRegistry"}
        )

***
2. TO CATCH AN ERROR (Use the Marker Classes):
***
You can catch errors at different levels of specificity.

    from . import exceptions_v3 as app_exc

    try:
        build_profile("my_profile")

    # A) Catch a highly specific error type using its Marker Class
    except app_exc.SectionConfigError as e:
        log.warning(f"Failed to build: Section config is bad: {e.message}")

    # B) Catch the parent class to handle all other config errors
    except app_exc.ProfileConfigError as e:
        log.critical(f"A critical profile config error occurred: {e.message}")
        # You can still check the code if you need to
        if e.code_enum == enums.ProfileConfigCode.PROFILE_VALIDATION_FAILED:
            # ... handle root validation failure ...
            
    # C) Catch the 5xx system-wide base class
    except app_exc.ResponseAdapterError as e:
        log.error(f"An internal adapter error occurred: {e.code}")
        
    # D) Catch the 4xx request error
    except app_exc.ProfileNotFoundError as e:
        return api_response(status=404, message=e.message)
```
-------------------------------------------------------------------------------
"""

from typing import Any, Dict, Optional, List
from .resbuilder_exceptions import ResponseException

# Import our new Enum definitions
from . import exc_enum as enums


# ================================================================================ #
# ### GROUP 1: CORE BASE EXCEPTIONS (The Foundation)
# ================================================================================ #
# These are the foundational 4xx and 5xx errors from which all other
# application exceptions in this file will inherit.

class ResponseAdapterError(ResponseException):
    """
    (5xx) The ultimate base class for all *internal system failures*
    within the ResponseAdapter engine.
    
    Catching this error implies a server-side bug or misconfiguration.
    """
    DEFAULT_CODE_PREFIX = "ADAPTER"

    def __init__(
        self,
        message: str,
        *,
        code: str,
        component_name: Optional[str] = None,
        original_exception: Optional[Exception] = None,
        correlation_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any
    ):
        _details = details if details is not None else {}
        _details["component"] = component_name
        if original_exception:
            _details["original_error"] = f"{type(original_exception).__name__}: {original_exception}"

        super().__init__(
            message=f"ResponseAdapter failed in {component_name or 'unknown'}: {message}",
            details=_details,
            severity=kwargs.pop("severity", "ERROR"),
            correlation_id=correlation_id,
            code=code,
            **kwargs
        )


class ProfileNotFoundError(ResponseException): 
    """
    (4xx) A specific, controlled exception for when a ResponseProfile is not found.
    
    This is a "Predictable Failure" (4xx-style) and indicates an error with
    the client's request, not a server bug.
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
            severity="WARN",
            correlation_id=correlation_id
        )


# ================================================================================ #
# ### GROUP 2: PROFILE & CONFIG ERRORS (HYBRID PATTERN)
# ================================================================================ #

class ProfileConfigError(ResponseAdapterError):
    """
    (5xx) Base exception for all profile definition & configuration errors.
    
    Raised when a profile fails pydantic.ValidationError, indicating a
    server-side configuration bug. This class provides a richer, type-safe
    error for handlers.

    This class and its children replace the old `InvalidProfileDefinitionError`.

    --------------------------------------------------------------------------
    HOW TO USE
    --------------------------------------------------------------------------
    
    [TO RAISE]
    raise ProfileConfigError.create(
        code=enums.ProfileConfigCode.SECTION_CONFIG_INVALID,
        message="Section 'details' has an invalid property 'foo'",
        profile_name="my_profile"
    )
    
    [TO CATCH]
    try:
        ...
    except app_exc.SectionConfigError as e:
        # Catches SECTION_CONFIG_INVALID
        log.warning(f"Bad section config: {e.message}")
        
    except app_exc.InvalidSchemaConfigError as e:
        # Catches SCHEMA_CONFIG_INVALID
        log.warning(f"Bad schema config: {e.message}")
        
    except app_exc.ProfileConfigError as e:
        # Catches all other config errors (e.g., PROFILE_VALIDATION_FAILED)
        log.critical(f"Generic config error: {e.message}")
    --------------------------------------------------------------------------
    """
    
    # --- Factory Maps (Private) ---
    _MARKER_MAP: Dict[enums.ProfileConfigCode, Any] = {}
    _DEFAULT_MESSAGES: Dict[enums.ProfileConfigCode, str] = {
        enums.ProfileConfigCode.PROFILE_PARSING_FAILED: "The raw profile data could not be parsed (e.g., invalid JSON).",
        enums.ProfileConfigCode.PROFILE_VALIDATION_FAILED: "The root ResponseProfile model is malformed and failed validation.",
        enums.ProfileConfigCode.PROFILE_CONSTRUCTION_FAILED: "An unexpected error occurred during profile construction.",
        enums.ProfileConfigCode.SECTION_CONFIG_INVALID: "A SectionConfig model is malformed and failed validation.",
        enums.ProfileConfigCode.SCHEMA_CONFIG_INVALID: "A SchemaConfig model is malformed and failed validation.",
        enums.ProfileConfigCode.RESOLVER_CONFIG_INVALID: "A ResolverConfig model is malformed and failed validation.",
        enums.ProfileConfigCode.DATA_SOURCE_CONFIG_INVALID: "A DataSourceConfig model is malformed and failed validation.",
        enums.ProfileConfigCode.VIEW_CONFIG_INVALID: "A ViewConfig model is malformed and failed validation.",
        enums.ProfileConfigCode.TRANSFORMER_CONFIG_INVALID: "A TransformerConfig model is malformed and failed validation.",
    }

    def __init__(
        self,
        message: str,
        *,
        code: enums.ProfileConfigCode,
        profile_name: Optional[str] = None,
        validation_errors: Optional[List[Dict[str, Any]]] = None,
        **kwargs: Any
    ):
        """
        Do not instantiate directly. Use the `.create()` factory.
        """
        details = kwargs.pop("details", {})
        details["profile_name"] = profile_name
        if validation_errors:
            # This directly stores the pydantic `e.errors()`
            details["validation_errors"] = validation_errors
        
        # Store the type-safe enum for handlers
        self.code_enum = code
        
        super().__init__(
            message=message,
            code=code.value,  # Use the string value (e.g., "SECTION_CONFIG_INVALID")
            details=details,
            component_name=kwargs.pop("component_name", "ProfileConfiguration"),
            severity=kwargs.pop("severity", "CRITICAL"),
            **kwargs
        )

    @classmethod
    def create(
        cls,
        code: enums.ProfileConfigCode,
        message: Optional[str] = None,
        *,
        profile_name: Optional[str] = None,
        validation_errors: Optional[List[Dict[str, Any]]] = None,
        **kwargs: Any
    ) -> "ProfileConfigError":
        """
        Factory to create a ProfileConfigError instance with the
        correct marker class for type-checking.
        
        Args:
            code: The `ProfileConfigCode` enum member.
            message: An optional message. If None, a default message
                     will be used based on the code.
            profile_name: The name of the profile that failed.
            validation_errors: The raw `e.errors()` output from a
                               Pydantic `ValidationError`.
            **kwargs: Additional details to pass to the exception.
        """
        # 1. Select the Error Class (Marker or Base)
        ErrorClass = cls._MARKER_MAP.get(code, cls)
        
        # 2. Select the Message (Custom or Default)
        final_message = message if message is not None else cls._DEFAULT_MESSAGES.get(code, "An unknown configuration error occurred.")
        
        return ErrorClass(
            message=final_message,
            code=code,
            profile_name=profile_name,
            validation_errors=validation_errors,
            **kwargs
        )

# --- Marker Classes (for GROUP 2) ---

class SectionConfigError(ProfileConfigError):
    """(5xx) Marker for `ProfileConfigCode.SECTION_CONFIG_INVALID`"""
    pass

class InvalidSchemaConfigError(ProfileConfigError):
    """(5xx) Marker for `ProfileConfigCode.SCHEMA_CONFIG_INVALID`"""
    pass

class ResolverConfigError(ProfileConfigError):
    """(5xx) Marker for `ProfileConfigCode.RESOLVER_CONFIG_INVALID`"""
    pass

class DataSourceConfigError(ProfileConfigError):
    """(5xx) Marker for `ProfileConfigCode.DATA_SOURCE_CONFIG_INVALID`"""
    pass

class ViewConfigError(ProfileConfigError):
    """(5xx) Marker for `ProfileConfigCode.VIEW_CONFIG_INVALID`"""
    pass

class TransformerConfigError(ProfileConfigError):
    """(5xx) Marker for `ProfileConfigCode.TRANSFORMER_CONFIG_INVALID`"""
    pass

# --- Map Population (for GROUP 2) ---
ProfileConfigError._MARKER_MAP = {
    enums.ProfileConfigCode.SECTION_CONFIG_INVALID: SectionConfigError,
    enums.ProfileConfigCode.SCHEMA_CONFIG_INVALID: InvalidSchemaConfigError,
    enums.ProfileConfigCode.RESOLVER_CONFIG_INVALID: ResolverConfigError,
    enums.ProfileConfigCode.DATA_SOURCE_CONFIG_INVALID: DataSourceConfigError,
    enums.ProfileConfigCode.VIEW_CONFIG_INVALID: ViewConfigError,
    enums.ProfileConfigCode.TRANSFORMER_CONFIG_INVALID: TransformerConfigError,
}


# ================================================================================ #
# ### GROUP 3: REGISTRY & FACTORY ERRORS (HYBRID PATTERN)
# ================================================================================ #

class RegistryError(ResponseAdapterError):
    """
    (5xx) Base exception for errors occurring within any component registry
    or factory (e.g., BuilderRegistry, SchemaFactory).

    --------------------------------------------------------------------------
    HOW TO USE
    --------------------------------------------------------------------------
    
    [TO RAISE]
    raise RegistryError.create(
        code=enums.RegistryCode.ITEM_NOT_FOUND,
        details={"item_name": "MyBuilder", "registry": "BuilderRegistry"}
    )
    
    [TO CATCH]
    try:
        ...
    except app_exc.RegistryItemNotFoundError as e:
        # Catches ITEM_NOT_FOUND
        log.error(f"Missing component: {e.message}")
        
    except app_exc.RegistryError as e:
        # Catches all other registry errors
        log.critical(f"Registry failure: {e.message}")
    --------------------------------------------------------------------------
    """
    
    _MARKER_MAP: Dict[enums.RegistryCode, Any] = {}
    _DEFAULT_MESSAGES: Dict[enums.RegistryCode, str] = {
        enums.RegistryCode.ITEM_ALREADY_EXISTS: "An item with this name is already registered.",
        enums.RegistryCode.ITEM_NOT_FOUND: "The requested item was not found in the registry.",
        enums.RegistryCode.SCHEMA_CREATION_FAILED: "The dynamic Pydantic schema could not be created.",
        # New default messages
        enums.RegistryCode.FACTORY_INVALID: "The factory provided for registration is invalid or malformed.",
        enums.RegistryCode.FACTORY_RETURN_TYPE_MISMATCH: "The factory's return type annotation does not match the expected type.",
        enums.RegistryCode.VALIDATOR_INVALID: "The provided validator is invalid or not callable.",
        enums.RegistryCode.ITEM_NOT_BUILDABLE: "The registered item cannot be built or resolved.",
        enums.RegistryCode.REGISTRY_CONFIG_INVALID: "Registry configuration is invalid.",
        enums.RegistryCode.REGISTRY_ALREADY_EXISTS: "A registry with this name is already registered in the store.",
        enums.RegistryCode.REGISTRY_NOT_FOUND: "The requested registry was not found in the store.",
    }

    def __init__(
        self,
        message: str,
        *,
        code: enums.RegistryCode,
        **kwargs: Any
    ):
        """
        Do not instantiate directly. Use the `.create()` factory.
        """
        self.code_enum = code
        kwargs.setdefault("component_name", "Registry")
        
        super().__init__(
            message=message,
            code=code.value,
            **kwargs
        )

    @classmethod
    def create(
        cls,
        code: enums.RegistryCode,
        message: Optional[str] = None,
        **kwargs: Any
    ) -> "RegistryError":
        """
        Factory to create a RegistryError instance.
        
        Args:
            code: The `RegistryCode` enum member.
            message: An optional message. If None, a default message
                     will be used.
            **kwargs: Additional details to pass. `item_name` and
                      `registry_name` are common.
        """
        ErrorClass = cls._MARKER_MAP.get(code, cls)
        
        # Populate details from kwargs if message is default
        if message is None:
            default_msg = cls._DEFAULT_MESSAGES.get(code, "An unknown registry error occurred.")
            item_name = kwargs.get("details", {}).get("item_name", "unknown item")
            final_message = f"{default_msg} (Item: '{item_name}')"
        else:
            final_message = message

        return ErrorClass(
            message=final_message,
            code=code,
            **kwargs
        )

# --- Marker Classes (for GROUP 3) ---

class RegistryItemAlreadyExistsError(RegistryError):
    """(5xx) Marker for `RegistryCode.ITEM_ALREADY_EXISTS`"""
    pass

class RegistryItemNotFoundError(RegistryError):
    """(5xx) Marker for `RegistryCode.ITEM_NOT_FOUND`"""
    pass

class SchemaCreationError(RegistryError):
    """(5xx) Marker for `RegistryCode.SCHEMA_CREATION_FAILED`"""
    pass

# New Marker Classes
class FactoryInvalidError(RegistryError):
    """(5xx) Marker for `RegistryCode.FACTORY_INVALID`"""
    pass

class FactoryReturnTypeMismatchError(RegistryError):
    """(5xx) Marker for `RegistryCode.FACTORY_RETURN_TYPE_MISMATCH`"""
    pass

class ValidatorInvalidError(RegistryError):
    """(5xx) Marker for `RegistryCode.VALIDATOR_INVALID`"""
    pass

class ItemNotBuildableError(RegistryError):
    """(5xx) Marker for `RegistryCode.ITEM_NOT_BUILDABLE`"""
    pass

class RegistryConfigInvalidError(RegistryError):
    """(5xx) Marker for `RegistryCode.REGISTRY_CONFIG_INVALID`"""
    pass

class RegistryAlreadyExistsError(RegistryError):
    """(5xx) Marker for `RegistryCode.REGISTRY_ALREADY_EXISTS`"""
    pass

class RegistryNotFoundError(RegistryError):
    """(5xx) Marker for `RegistryCode.REGISTRY_NOT_FOUND`"""
    pass

# --- Map Population (for GROUP 3) ---
RegistryError._MARKER_MAP = {
    enums.RegistryCode.ITEM_ALREADY_EXISTS: RegistryItemAlreadyExistsError,
    enums.RegistryCode.ITEM_NOT_FOUND: RegistryItemNotFoundError,
    enums.RegistryCode.SCHEMA_CREATION_FAILED: SchemaCreationError,
    # New Map entries
    enums.RegistryCode.FACTORY_INVALID: FactoryInvalidError,
    enums.RegistryCode.FACTORY_RETURN_TYPE_MISMATCH: FactoryReturnTypeMismatchError,
    enums.RegistryCode.VALIDATOR_INVALID: ValidatorInvalidError,
    enums.RegistryCode.ITEM_NOT_BUILDABLE: ItemNotBuildableError,
    enums.RegistryCode.REGISTRY_CONFIG_INVALID: RegistryConfigInvalidError,
    enums.RegistryCode.REGISTRY_ALREADY_EXISTS: RegistryAlreadyExistsError,
    enums.RegistryCode.REGISTRY_NOT_FOUND: RegistryNotFoundError,
}


# ================================================================================ #
# ### GROUP 3.1: SCHEMA REGISTRY ERRORS (HYBRID PATTERN)
# ================================================================================ #

class SchemaError(ResponseAdapterError):
    """
    (5xx) Base exception for errors occurring within the Schema registries
    (e.g., SimpleSchemaRegistry, DBSchemaRegistry).
    """
    
    _MARKER_MAP: Dict[enums.SchemaCode, Any] = {}
    _DEFAULT_MESSAGES: Dict[enums.SchemaCode, str] = {
        enums.SchemaCode.UNSUPPORTED_SCHEMA_TYPE: "The provided schema is not a supported type.",
        enums.SchemaCode.SCHEMA_ALREADY_REGISTERED: "A schema with this name is already registered.",
        enums.SchemaCode.SCHEMA_NOT_FOUND: "The requested schema was not found in the registry.",
    }

    def __init__(
        self,
        message: str,
        *,
        code: enums.SchemaCode,
        **kwargs: Any
    ):
        """
        Do not instantiate directly. Use the `.create()` factory.
        """
        self.code_enum = code
        kwargs.setdefault("component_name", "SchemaRegistry")
        
        super().__init__(
            message=message,
            code=code.value,
            **kwargs
        )

    @classmethod
    def create(
        cls,
        code: enums.SchemaCode,
        message: Optional[str] = None,
        **kwargs: Any
    ) -> "SchemaError":
        """
        Factory to create a SchemaError instance.
        """
        ErrorClass = cls._MARKER_MAP.get(code, cls)
        
        if message is None:
            default_msg = cls._DEFAULT_MESSAGES.get(code, "An unknown schema registry error occurred.")
            # Use item_name from details if provided, else use a default
            details = kwargs.get("details", {})
            item_name = details.get("item_name", details.get("schema_name", "unknown schema"))
            final_message = f"{default_msg} (Item: '{item_name}')"
        else:
            final_message = message

        return ErrorClass(
            message=final_message,
            code=code,
            **kwargs
        )

# --- Marker Classes (for GROUP 3.1) ---

class UnsupportedSchemaTypeError(SchemaError):
    """(5xx) Marker for `SchemaCode.UNSUPPORTED_SCHEMA_TYPE`"""
    pass

class SchemaAlreadyRegisteredError(SchemaError):
    """(5xx) Marker for `SchemaCode.SCHEMA_ALREADY_REGISTERED`"""
    pass

class SchemaNotFoundError(SchemaError):
    """(5xx) Marker for `SchemaCode.SCHEMA_NOT_FOUND`"""
    pass

# --- Map Population (for GROUP 3.1) ---
SchemaError._MARKER_MAP = {
    enums.SchemaCode.UNSUPPORTED_SCHEMA_TYPE: UnsupportedSchemaTypeError,
    enums.SchemaCode.SCHEMA_ALREADY_REGISTERED: SchemaAlreadyRegisteredError,
    enums.SchemaCode.SCHEMA_NOT_FOUND: SchemaNotFoundError,
}


# ================================================================================ #
# ### GROUP 3.2: PROFILE REGISTRY ERRORS (HYBRID PATTERN)
# ================================================================================ #

class ProfileRegistryError(ResponseAdapterError):
    """
    (5xx) Base exception for errors occurring within the ResponseProfileRegistry.
    """
    
    _MARKER_MAP: Dict[enums.ProfileRegistryCode, Any] = {}
    _DEFAULT_MESSAGES: Dict[enums.ProfileRegistryCode, str] = {
        enums.ProfileRegistryCode.PROFILE_ALREADY_REGISTERED: "A response profile with this name is already registered.",
        enums.ProfileRegistryCode.PROFILE_NOT_FOUND: "The requested response profile was not found in the registry.",
    }

    def __init__(
        self,
        message: str,
        *,
        code: enums.ProfileRegistryCode,
        **kwargs: Any
    ):
        """
        Do not instantiate directly. Use the `.create()` factory.
        """
        self.code_enum = code
        kwargs.setdefault("component_name", "ProfileRegistry")
        
        super().__init__(
            message=message,
            code=code.value,
            **kwargs
        )

    @classmethod
    def create(
        cls,
        code: enums.ProfileRegistryCode,
        message: Optional[str] = None,
        **kwargs: Any
    ) -> "ProfileRegistryError":
        """
        Factory to create a ProfileRegistryError instance.
        """
        ErrorClass = cls._MARKER_MAP.get(code, cls)
        
        if message is None:
            default_msg = cls._DEFAULT_MESSAGES.get(code, "An unknown profile registry error occurred.")
            # Use item_name from details if provided, else use a default
            details = kwargs.get("details", {})
            item_name = details.get("item_name", details.get("profile_name", "unknown profile"))
            final_message = f"{default_msg} (Item: '{item_name}')"
        else:
            final_message = message

        return ErrorClass(
            message=final_message,
            code=code,
            **kwargs
        )

# --- Marker Classes (for GROUP 3.2) ---

class ProfileAlreadyRegisteredError(ProfileRegistryError):
    """(5xx) Marker for `ProfileRegistryCode.PROFILE_ALREADY_REGISTERED`"""
    pass

class ProfileNotFoundError(ProfileRegistryError):
    """(5xx) Marker for `ProfileRegistryCode.PROFILE_NOT_FOUND` (different from the 4xx ProfileNotFoundError)"""
    pass

# --- Map Population (for GROUP 3.2) ---
ProfileRegistryError._MARKER_MAP = {
    enums.ProfileRegistryCode.PROFILE_ALREADY_REGISTERED: ProfileAlreadyRegisteredError,
    enums.ProfileRegistryCode.PROFILE_NOT_FOUND: ProfileNotFoundError,
}


# ================================================================================ #
# ### GROUP 4: TYPE VALIDATION ERRORS (HYBRID PATTERN)
# ================================================================================ #

class TypeValidationFailure(ResponseAdapterError):
    """
    (5xx) Base exception for data type/schema validation failures.
    
    Raised when data violates a type contract between pipeline steps or
    fails final Pydantic validation.

    --------------------------------------------------------------------------
    HOW TO USE
    --------------------------------------------------------------------------
    
    [TO RAISE]
    ```
    raise TypeValidationFailure.create(
        code=enums.ValidationCode.INVALID_SCHEMA_DATA,
        details={"schema_name": "MySchema", "validation_errors": pydantic_errors}
    )
    ```
    
    [TO CATCH]
    ```
    try:
        ...
    except app_exc.InvalidSchemaDataError as e:
        # Catches final data validation failures
        log.warning(f"Invalid data for schema: {e.details.get('schema_name')}")
        
    except app_exc.TypeValidationFailure as e:
        # Catches generic type mismatches
        log.error(f"Type validation failed: {e.message}")
    ```
    --------------------------------------------------------------------------
    """
    
    _MARKER_MAP: Dict[enums.ValidationCode, Any] = {}
    _DEFAULT_MESSAGES: Dict[enums.ValidationCode, str] = {
        enums.ValidationCode.GENERIC_TYPE_FAILURE: "Data failed an internal type validation check.",
        enums.ValidationCode.INVALID_SECTION_TYPE: "The provided section object was not of the expected type.",
        enums.ValidationCode.INVALID_SCHEMA_DATA: "Data failed to validate against the Pydantic schema.",
        enums.ValidationCode.METADATA_VALIDATION_FAILED: "The ResponseMetadata model is malformed and failed validation.",
        enums.ValidationCode.CLIENT_RESPONSE_VALIDATION_FAILURE: "The final client response envelope failed Pydantic validation.",
    }

    def __init__(
        self,
        message: str,
        *,
        code: enums.ValidationCode,
        original_exception: Optional[Exception] = None,
        **kwargs: Any
    ):
        """
        Do not instantiate directly. Use the `.create()` factory.
        """
        self.code_enum = code
        kwargs.setdefault("component_name", "TypeValidation")
        
        super().__init__(
            message=message,
            code=code.value,
            original_exception=original_exception,
            **kwargs
        )

    @classmethod
    def create(
        cls,
        code: enums.ValidationCode,
        message: Optional[str] = None,
        **kwargs: Any
    ) -> "TypeValidationFailure":
        """
        Factory to create a TypeValidationFailure instance.
        
        Args:
            code: The `ValidationCode` enum member.
            message: An optional message. If None, a default message
                     will be used.
            **kwargs: Additional details. `expected_type`, `received_type`,
                      `schema_name`, `validation_details` are common.
        """
        ErrorClass = cls._MARKER_MAP.get(code, cls)
        final_message = message if message is not None else cls._DEFAULT_MESSAGES.get(code, "An unknown validation error occurred.")
        
        return ErrorClass(
            message=final_message,
            code=code,
            **kwargs
        )

# --- Marker Classes (for GROUP 4) ---

class InvalidSectionTypeError(TypeValidationFailure):
    """(5xx) Marker for `ValidationCode.INVALID_SECTION_TYPE`"""
    pass

class InvalidSchemaDataError(TypeValidationFailure):
    """(5xx) Marker for `ValidationCode.INVALID_SCHEMA_DATA`"""
    pass

class ClientResponseValidationError(TypeValidationFailure):
    """(5xx) Marker for `ValidationCode.CLIENT_RESPONSE_VALIDATION_FAILURE`"""
    pass

# --- Map Population (for GROUP 4) ---
TypeValidationFailure._MARKER_MAP = {
    enums.ValidationCode.INVALID_SECTION_TYPE: InvalidSectionTypeError,
    enums.ValidationCode.INVALID_SCHEMA_DATA: InvalidSchemaDataError,
    enums.ValidationCode.CLIENT_RESPONSE_VALIDATION_FAILURE: ClientResponseValidationError,
}


# ================================================================================ #
# ### GROUP 5: SECTION BUILDER ERRORS (HYBRID PATTERN)
# ================================================================================ #

class SectionBuilderError(ResponseAdapterError):
    """
    (5xx) Base exception for all SectionBuilder runtime errors.
    
    Covers failures during initialization or the data pipeline
    (resolve/transform).

    --------------------------------------------------------------------------
    HOW TO USE
    --------------------------------------------------------------------------
    
    [TO RAISE]
    raise SectionBuilderError.create(
        code=enums.SectionBuilderCode.TRANSFORMATION_FAILURE,
        message="Transformer 'MyTransformer' failed.",
        details={"plugin_name": "MyTransformer"}
    )
    
    [TO CATCH]
    try:
        ...
    except app_exc.TransformationError as e:
        # Catches resolver or transformer failures
        log.error(f"Data pipeline failed: {e.message}")
        
    except app_exc.SectionBuilderError as e:
        # Catches other builder errors (e.g., init)
        log.error(f"Section builder failed: {e.message}")
    --------------------------------------------------------------------------
    """
    
    _MARKER_MAP: Dict[enums.SectionBuilderCode, Any] = {}
    _DEFAULT_MESSAGES: Dict[enums.SectionBuilderCode, str] = {
        enums.SectionBuilderCode.INITIALIZATION_FAILURE: "The SectionBuilder could not be initialized.",
        enums.SectionBuilderCode.TRANSFORMATION_FAILURE: "The data resolver or transformer pipeline failed during execution.",
        enums.SectionBuilderCode.GENERIC_BUILD_FAILURE: "An unexpected error occurred during the section build process.",
        enums.SectionBuilderCode.VIEW_ASSEMBLY_FAILURE: "The View Assembler failed to map provider outputs to the final view.",
        enums.SectionBuilderCode.SCHEMA_MAPPING_FAILURE: "The Schema Processor failed to map source data to the target schema.",
        enums.SectionBuilderCode.SCHEMA_NOT_FOUND_IN_REGISTRY: "The requested schema could not be found in the registry.",
    }

    def __init__(
        self,
        message: str,
        *,
        code: enums.SectionBuilderCode,
        section_name: Optional[str] = None,
        builder_class_name: Optional[str] = None,
        original_exception: Optional[Exception] = None,
        **kwargs: Any
    ):
        """
        Do not instantiate directly. Use the `.create()` factory.
        """
        details = kwargs.pop("details", {})
        details["section_name"] = section_name
        details["builder_class_name"] = builder_class_name
        
        self.code_enum = code
        
        super().__init__(
            message=message,
            code=code.value,
            details=details,
            component_name=kwargs.pop("component_name", builder_class_name or "SectionBuilder"),
            original_exception=original_exception,
            **kwargs
        )

    @classmethod
    def create(
        cls,
        code: enums.SectionBuilderCode,
        message: Optional[str] = None,
        **kwargs: Any
    ) -> "SectionBuilderError":
        """
        Factory to create a SectionBuilderError instance.
        
        Args:
            code: The `SectionBuilderCode` enum member.
            message: An optional message. If None, a default message
                     will be used.
            **kwargs: Additional details. `section_name`, `plugin_name`, etc.
        """
        ErrorClass = cls._MARKER_MAP.get(code, cls)
        final_message = message if message is not None else cls._DEFAULT_MESSAGES.get(code, "An unknown section builder error occurred.")
        
        return ErrorClass(
            message=final_message,
            code=code,
            **kwargs
        )

# --- Marker Classes (for GROUP 5) ---

class BuilderInitializationError(SectionBuilderError):
    """(5xx) Marker for `SectionBuilderCode.INITIALIZATION_FAILURE`"""
    pass

class ViewAssemblyError(SectionBuilderError):
    """(5xx) Marker for `SectionBuilderCode.VIEW_ASSEMBLY_FAILURE`"""
    pass

class SchemaMappingError(SectionBuilderError):
    """(5xx) Marker for `SectionBuilderCode.SCHEMA_MAPPING_FAILURE`"""
    pass

class SchemaRegistryError(SectionBuilderError):
    """(5xx) Marker for `SectionBuilderCode.SCHEMA_NOT_FOUND_IN_REGISTRY`"""
    pass

class TransformationError(SectionBuilderError):
    """
    (5xx) Base exception for errors occurring during data transformation.

    This class and its children replace the old `TransformationError` from `exceptions.py`.
    """
    _MARKER_MAP: Dict[enums.TransformationCode, Any] = {}

    
    _DEFAULT_MESSAGES: Dict[enums.TransformationCode, str] = {
        enums.TransformationCode.CONFIG_INVALID: "Transformer configuration is invalid.",
        enums.TransformationCode.VALIDATION_FAILURE: "Input or output data failed validation for the transformer.",
        enums.TransformationCode.INVALID_INPUT_TYPE: "The input data type does not match the transformer's expected 'consumes' contract.",
        enums.TransformationCode.INVALID_INPUT_DATA: "The input data is missing required fields or has invalid values.",
        enums.TransformationCode.INVALID_OUTPUT_TYPE: "The output data type does not match the transformer's expected 'produces' contract.",
        enums.TransformationCode.TRANSFORMATION_FAILURE: "An unexpected error occurred during data transformation execution.",
        enums.TransformationCode.RESOURCE_NOT_FOUND: "A resource required by the transformer could not be found.",
    }

    def __init__(
        self,
        message: str,
        *,
        code: enums.TransformationCode,
        transformer_name: Optional[str] = None,
        original_exception: Optional[Exception] = None,
        **kwargs: Any
    ):
        """
        Do not instantiate directly. Use the `.create()` factory.
        """
        details = kwargs.pop("details", {})
        details["transformer_name"] = transformer_name

        self.code_enum = code

        super().__init__(
            message=message,
            code=enums.SectionBuilderCode.TRANSFORMATION_FAILURE, # Map to the generic builder code
            details=details,
            component_name=kwargs.pop("component_name", transformer_name or "Transformation"),
            original_exception=original_exception,
            **kwargs
        )

    @classmethod
    def create(
        cls,
        code: enums.TransformationCode,
        message: Optional[str] = None,
        *,
        transformer_name: Optional[str] = None,
        original_exception: Optional[Exception] = None,
        **kwargs: Any
    ) -> "TransformationError":
        """
        Factory to create a TransformationError instance.
        """
        ErrorClass = cls._MARKER_MAP.get(code, cls)
        final_message = message if message is not None else cls._DEFAULT_MESSAGES.get(code, "An unknown transformation error occurred.")

        return ErrorClass(
            message=final_message,
            code=code,
            transformer_name=transformer_name,
            original_exception=original_exception,
            **kwargs
        )

# --- Map Population (for GROUP 5) ---
SectionBuilderError._MARKER_MAP = {
    enums.SectionBuilderCode.INITIALIZATION_FAILURE: BuilderInitializationError,
    enums.SectionBuilderCode.VIEW_ASSEMBLY_FAILURE: ViewAssemblyError,
    enums.SectionBuilderCode.SCHEMA_MAPPING_FAILURE: SchemaMappingError,
    enums.SectionBuilderCode.SCHEMA_NOT_FOUND_IN_REGISTRY: SchemaRegistryError,
}

# --- Marker Classes for TransformationError ---

class TransformerConfigInvalidError(TransformationError):
    """(5xx) Marker for `TransformationCode.CONFIG_INVALID`"""
    pass

class TransformerValidationFailure(TransformationError):
    """(5xx) Marker for `TransformationCode.VALIDATION_FAILURE`"""
    pass

class TransformerInvalidInputTypeError(TransformationError):
    """(5xx) Marker for `TransformationCode.INVALID_INPUT_TYPE`"""
    pass

class TransformerInvalidInputDataError(TransformationError):
    """(5xx) Marker for `TransformationCode.INVALID_INPUT_DATA`"""
    pass

class TransformerInvalidOutputTypeError(TransformationError):
    """(5xx) Marker for `TransformationCode.INVALID_OUTPUT_TYPE`"""
    pass

class TransformerExecutionError(TransformationError):
    """(5xx) Marker for `TransformationCode.TRANSFORMATION_FAILURE`"""
    pass

class TransformerResourceNotFoundError(TransformationError):
    """(5xx) Marker for `TransformationCode.RESOURCE_NOT_FOUND`"""
    pass

# --- Map Population for TransformationError ---
TransformationError._MARKER_MAP = {
    enums.TransformationCode.CONFIG_INVALID: TransformerConfigInvalidError,
    enums.TransformationCode.VALIDATION_FAILURE: TransformerValidationFailure,
    enums.TransformationCode.INVALID_INPUT_TYPE: TransformerInvalidInputTypeError,
    enums.TransformationCode.INVALID_INPUT_DATA: TransformerInvalidInputDataError,
    enums.TransformationCode.INVALID_OUTPUT_TYPE: TransformerInvalidOutputTypeError,
    enums.TransformationCode.TRANSFORMATION_FAILURE: TransformerExecutionError,
    enums.TransformationCode.RESOURCE_NOT_FOUND: TransformerResourceNotFoundError,
}