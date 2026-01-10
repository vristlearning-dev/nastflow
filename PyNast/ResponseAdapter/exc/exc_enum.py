"""
Response Adapter V3 - Exception Error Codes (Enums)
---------------------------------------------------

This module defines the canonical, machine-readable error codes for the
Response Adapter's exception raising system.

These Enums are the single source of truth for all specific error types.
They are used by the factory methods in `exceptions_v3.py` to construct
the correct, typed exception objects.
"""

from enum import Enum

__all__ = [
    "ProfileConfigCode",
    "RegistryCode",
    "ValidationCode",
    "SectionBuilderCode",
    "TransformationCode",
    "SchemaCode",
    "ProfileRegistryCode",
]


class ProfileConfigCode(Enum):
    """
    Unique error codes for all Profile & Configuration errors.
    
    Each code maps to a specific Pydantic model from `profile_models.py`
    that has failed validation, indicating a server-side configuration bug.
    """
    
    # For raw parsing errors (e.g., invalid JSON)
    PROFILE_PARSING_FAILED = "PROFILE_PARSING_FAILED"
    
    # For failures during Pydantic model validation
    PROFILE_VALIDATION_FAILED = "PROFILE_VALIDATION_FAILED"
    
    # For other unexpected errors during construction
    PROFILE_CONSTRUCTION_FAILED = "PROFILE_CONSTRUCTION_FAILED"

    # For profile_models.SectionConfig
    SECTION_CONFIG_INVALID = "SECTION_CONFIG_INVALID"
    
    # For profile_models.SchemaConfig
    SCHEMA_CONFIG_INVALID = "SCHEMA_CONFIG_INVALID"
    
    # For profile_models.ResolverConfig
    RESOLVER_CONFIG_INVALID = "RESOLVER_CONFIG_INVALID"
    
    # For profile_models.DataSourceConfig
    DATA_SOURCE_CONFIG_INVALID = "DATA_SOURCE_CONFIG_INVALID"
    
    # For profile_models.ViewConfig
    VIEW_CONFIG_INVALID = "VIEW_CONFIG_INVALID"
    
    # For profile_models.TransformerConfig
    TRANSFORMER_CONFIG_INVALID = "TRANSFORMER_CONFIG_INVALID"

    


class RegistryCode(Enum):
    """
    Unique, machine-readable error codes for all Registry & Factory errors.
    """
    ITEM_ALREADY_EXISTS = "REGISTRY_ITEM_ALREADY_EXISTS"
    ITEM_NOT_FOUND = "REGISTRY_ITEM_NOT_FOUND"
    SCHEMA_CREATION_FAILED = "SCHEMA_CREATION_FAILED"
    
    # New codes for factory-related issues
    FACTORY_INVALID = "ERR_REGISTRY_FACTORY_INVALID"
    FACTORY_RETURN_TYPE_MISMATCH = "ERR_REGISTRY_FACTORY_RETURN_TYPE_MISMATCH"
    VALIDATOR_INVALID = "ERR_REGISTRY_VALIDATOR_INVALID"
    ITEM_NOT_BUILDABLE = "ERR_REGISTRY_ITEM_NOT_BUILDABLE"

    # New codes for registry configuration/store issues
    REGISTRY_CONFIG_INVALID = "ERR_REGISTRY_CONFIG_INVALID"
    REGISTRY_ALREADY_EXISTS = "ERR_REGISTRY_ALREADY_EXISTS"
    REGISTRY_NOT_FOUND = "ERR_REGISTRY_NOT_FOUND"


class ValidationCode(Enum):
    """
    Unique, machine-readable error codes for all Type Validation errors.
    """
    # For generic type contract violations
    GENERIC_TYPE_FAILURE = "ERR_TYPE_VALIDATION_FAILURE"
    
    # For an invalid section object type
    INVALID_SECTION_TYPE = "ERR_INVALID_SECTION_TYPE"
    
    # For data failing final Pydantic schema validation
    INVALID_SCHEMA_DATA = "ERR_INVALID_SCHEMA_DATA"

    # For final ClientResponse envelope validation failures
    CLIENT_RESPONSE_VALIDATION_FAILURE = "ERR_CLIENT_RESPONSE_VALIDATION_FAILURE"

    # for meta data validation
    METADATA_VALIDATION_FAILED = "METADATA_VALIDATION_FAILED"

    # For Pydantic-specific validation failures
    PYDANTIC_VALIDATION_FAILURE = "ERR_PYDANTIC_VALIDATION_FAILURE"

    # For config errors where a validator is not a function
    VALIDATOR_NOT_CALLABLE = "ERR_VALIDATOR_NOT_CALLABLE"

    # For failures in custom validation logic
    CUSTOM_VALIDATION_FAILURE = "ERR_CUSTOM_VALIDATION_FAILURE"

    # For simple isinstance type mismatches
    INSTANCE_TYPE_MISMATCH = "ERR_INSTANCE_TYPE_MISMATCH"

    # For when a type string is not in the registry
    UNKNOWN_TYPE_IDENTIFIER = "ERR_UNKNOWN_TYPE_IDENTIFIER"


class SectionBuilderCode(Enum):
    """
    Unique, machine-readable error codes for all Section Builder errors.
    """
    # For failures during builder __init__
    INITIALIZATION_FAILURE = "ERR_BUILDER_INIT_FAILURE"
    
    # For failures in the data resolver or transformer pipeline
    TRANSFORMATION_FAILURE = "ERR_DATA_PIPELINE_FAILURE"
    
    # A generic code for other builder-related runtime errors
    GENERIC_BUILD_FAILURE = "ERR_SECTION_BUILDER"

    # For failures during the final view assembly (glom mapping)
    VIEW_ASSEMBLY_FAILURE = "ERR_VIEW_ASSEMBLY_FAILURE"

    # For failures during schema data mapping (glom)
    SCHEMA_MAPPING_FAILURE = "ERR_SCHEMA_MAPPING_FAILURE"

    # For failures when a schema is not found in the registry
    SCHEMA_NOT_FOUND_IN_REGISTRY = "ERR_SCHEMA_NOT_FOUND"


class TransformationCode(Enum):
    """
    Unique, machine-readable error codes for all Data Transformation errors.
    """
    CONFIG_INVALID = "TRANSFORMER_CONFIG_INVALID"
    VALIDATION_FAILURE = "TRANSFORMER_VALIDATION_FAILURE"
    INVALID_INPUT_TYPE = "TRANSFORMER_INVALID_INPUT_TYPE"
    INVALID_INPUT_DATA = "TRANSFORMER_INVALID_INPUT_DATA"
    INVALID_OUTPUT_TYPE = "TRANSFORMER_INVALID_OUTPUT_TYPE"
    TRANSFORMATION_FAILURE = "TRANSFORMER_EXECUTION_FAILURE"
    RESOURCE_NOT_FOUND = "TRANSFORMER_RESOURCE_NOT_FOUND"

class SchemaCode(Enum):
    """
    Unique, machine-readable error codes for schema-related operations.
    """
    UNSUPPORTED_SCHEMA_TYPE = "SCHEMA_UNSUPPORTED_TYPE"
    SCHEMA_ALREADY_REGISTERED = "SCHEMA_ALREADY_REGISTERED"
    SCHEMA_NOT_FOUND = "SCHEMA_NOT_FOUND"

class ProfileRegistryCode(Enum):
    """
    Unique, machine-readable error codes for ResponseProfile registry operations.
    """
    PROFILE_ALREADY_REGISTERED = "PROFILE_ALREADY_REGISTERED"
    PROFILE_NOT_FOUND = "PROFILE_NOT_FOUND"