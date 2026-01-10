from abc import ABC, abstractmethod
from typing import Any, Dict, List, Type, Union, Mapping
from pydantic import BaseModel, ValidationError as PyValidationError, TypeAdapter

# --- V3 Exception Imports ---
from PyNast.ResponseAdapter.exc import exc as app_exc, exc_enum as enums

# --- Import Dependencies ---
from PyNast.ResponseAdapter.profiles import SchemaConfig
# Import the correct V3-refactored registry
from PyNast.ResponseAdapter.registries import SimpleSchemaRegistry as SchemaRegistry


class InvalidDataFormatError(app_exc.SchemaError):
    """
    Custom exception for when transformed data is not in an
    expected format (e.g., not a dictionary when one is required).
    """
    pass


# --- Strategy Interface ---

class BaseSchemaStrategy(ABC):
    """
    Abstract Base Class for schema creation strategies.

    Defines the common interface for preparing data (if needed) and
    creating the final, validated schema object(s).
    """

    @abstractmethod
    def prepare_schema_data(self, transformed_data: Any, schema_config: SchemaConfig) -> None:
        """
        Prepares and validates the input data for schema creation.
        This step allows strategies to extract, merge, or validate data
        before the final `create_schema` call.

        Args:
            transformed_data (Any): The raw data from the
                resolver/transformer.
            schema_config (SchemaConfig): The configuration for this schema.

        Raises:
            - MissingDataFieldException: If a required `data_field` is missing.
            - InvalidModelInstanceError: If data is not a Django Model/QuerySet
              when one is expected.
            - InvalidDataFormatError: If data is not a dictionary when one
              is expected.
        """
        pass

    @abstractmethod
    def create_schema(self, schema_config: SchemaConfig) -> Union[BaseModel, List[BaseModel], Dict[str, Any], List[Dict[str, Any]]]:
        """
        Creates, validates, and returns the final schema object(s).

        This method should be called *after* `prepare_schema_data`.

        Args:
            schema_config (SchemaConfig): The configuration for this schema.

        Returns:
            A single validated schema instance or a list of them.

        Raises:
            - SchemaNotFoundError: If the schema name is not in the registry.
            - SchemaTypeError: If the registered class is not of the
              expected type.
            - PydanticValidationError: If the data fails validation against
              the schema.
            - EmptyQuerySetError: If a Ninja schema is built from an
              empty QuerySet.
        """
        pass


# --- Concrete Strategies ---

class PydanticSchemaStrategy(BaseSchemaStrategy):
    """
    Strategy for creating pure Pydantic `BaseModel` schemas.
    (e.g., `DataFrameTableSchema` or `ErrorSummarySchema`).

    This strategy merges static data from `schema_config.fields` with
    the dynamic `transformed_data` before validation.
    """

    def __init__(self) -> None:
        self._prepared_data: Dict[str, Any] = {}

    def _validate_pydantic_schema_class(self, SchemaClass: Type, schema_name: str) -> None:
        """Helper to validate that the retrieved schema class is a Pydantic BaseModel."""
        if not issubclass(SchemaClass, BaseModel):
            raise app_exc.SchemaError.create(
                code=enums.SchemaCode.UNSUPPORTED_SCHEMA_TYPE,
                message=f"Schema '{schema_name}' is not a Pydantic BaseModel subclass.",
                details={"schema_name": schema_name,
                         "retrieved_type": type(SchemaClass).__name__}
            )

    def prepare_schema_data(self, transformed_data: Any, schema_config: SchemaConfig) -> None:
        """
        Prepares data for Pydantic schema creation by merging static fields
        from `schema_config.fields` with the dynamic `transformed_data`.

        Args:
            transformed_data (Any): The dynamic data (e.g., a dict).
            schema_config (SchemaConfig): The configuration object.

        Raises:
            SchemaBuildError: If `schema_config.fields` is not a dictionary.
            InvalidDataFormatError: If `transformed_data` cannot be
                converted to a dictionary.
        """
        if not isinstance(schema_config.fields, Mapping):
            raise app_exc.TypeValidationFailure.create(
                code=enums.ValidationCode.GENERIC_TYPE_FAILURE,
                message="SchemaConfig.fields must be a dictionary-like object.",
                details={"schema_name": schema_config.schema_name,
                         "fields_type": type(schema_config.fields).__name__}
            )
        
        merged_data = schema_config.fields.copy()

        if isinstance(transformed_data, Mapping):
            merged_data.update(dict(transformed_data))
        else:
            # Try to convert non-mapping data (e.g., another Pydantic model)
            try:
                # Use TypeAdapter for robust conversion
                merged_data.update(TypeAdapter(
                    Dict[str, Any]).validate_python(transformed_data))
            except PyValidationError as e:
                raise app_exc.TypeValidationFailure.create(
                    code=enums.ValidationCode.GENERIC_TYPE_FAILURE,
                    message=f"Transformed data for Pydantic schema '{schema_config.schema_name}' is not a dictionary and cannot be converted.",
                    details={"transformed_data_type": type(transformed_data).__name__, "validation_errors": e.errors()},
                    original_exception=e
                ) from e
        
        self._prepared_data = merged_data

    def create_schema(self, schema_config: SchemaConfig) -> BaseModel:
        """
        Creates and validates the final Pydantic `BaseModel` object.

        Args:
            schema_config (SchemaConfig): The configuration object.

        Returns:
            BaseModel: An instantiated and validated Pydantic schema object.

        Raises:
            SchemaNotFoundError: If the schema name is not in the registry.
            SchemaTypeError: If the registered class is not a `BaseModel`.
            PydanticValidationError: If data fails Pydantic validation.
        """
        try:
            SchemaClass = SchemaRegistry.get(schema_config.schema_name)
            self._validate_pydantic_schema_class(
                SchemaClass, schema_config.schema_name)
        except app_exc.SchemaError as e:
            # Re-raise V3 SchemaError
            raise e
        except Exception as e:
            raise app_exc.SchemaError.create(
                code=enums.SchemaCode.SCHEMA_NOT_FOUND,
                message=f"An unexpected error occurred while retrieving schema '{schema_config.schema_name}'.",
                details={"schema_name": schema_config.schema_name},
                original_exception=e
            ) from e

        try:
            # Instantiate the Pydantic model with the merged data
            return SchemaClass(**self._prepared_data)
        except PyValidationError as e:
            raise app_exc.TypeValidationFailure.create(
                code=enums.ValidationCode.INVALID_SCHEMA_DATA,
                message=f"Pydantic validation failed for {SchemaClass.__name__}.",
                details={"validation_errors": e.errors(),
                         "prepared_data_keys": list(self._prepared_data.keys())},
                original_exception=e
            ) from e
