from __future__ import annotations
import logging
from typing import Any, List, Dict, Type, overload, TYPE_CHECKING, Union
from pydantic import BaseModel, TypeAdapter, ValidationError
from glom import glom, GlomError

from .profile_models import SchemaConfig
from PyNast.ResponseAdapter.registries.v2.store import RegistryManager # Use the alias
from PyNast.ResponseAdapter.registries.v2.base_registry_manager import FactoryEntry
from PyNast.ResponseAdapter.exc import exc as app_exc, exc_enum as enums
from .interfaces import ISchemaProcessor

import rich

if TYPE_CHECKING:
    from .profile_models import SchemaConfig
    from PyNast.ResponseAdapter.adapter.interfaces import IAdapterInput
    from PyNast.ResponseAdapter.transformers.typing import TypeValidator # Re-add if used elsewhere

logger = logging.getLogger(__name__)


class DefaultSchemaProcessor(ISchemaProcessor):
    """
    The default implementation of the ISchemaProcessor interface.

    This processor is responsible for the entire lifecycle of transforming a
    raw data payload into a validated Pydantic domain model based on the
    rules in a `SchemaConfig`. It receives its `pydantic_manager` dependency
    via constructor injection.
    """
    def __init__(self, pydantic_manager: RegistryManager): # <-- ADD REQUIRED DEPENDENCY
        self.pydantic_manager = pydantic_manager

    def _prepare_item_data(self, item: Dict, config: SchemaConfig) -> Dict:
        """
        Transforms a single raw data item into a schema-ready dictionary.

        This method is responsible for:
        1.  Applying the `data_mapping` rules from the `SchemaConfig` to
            extract and reshape data from the raw item using `glom`.
        2.  Injecting any `static_fields` defined in the config.

        Args:
            item: A single dictionary of raw data.
            config: The `SchemaConfig` containing the mapping rules.

        Returns:
            A new dictionary whose keys and structure match the fields of the
            target Pydantic schema, ready for validation.
        """
        schema_data = {}
        if config.data_mapping == "__root__":
            if not isinstance(item, dict):
                raise TypeError(f"{self.__class__.__name__} schema data preparation requires a dictionary for __root__ mapping, but got {type(item).__name__}.")
            schema_data = item.copy()
        else:
            for target_key, source_path in config.data_mapping.items():
                try:
                    schema_data[target_key] = glom(item, source_path)
                except GlomError as e:
                    raise app_exc.SectionBuilderError.create(
                        code=enums.SectionBuilderCode.SCHEMA_MAPPING_FAILURE,
                        message=f"Failed to map data for schema '{config.schema_name}'. Could not resolve source path '{source_path}'.",
                        details={"schema_name": config.schema_name, "target_key": target_key, "source_path": source_path},
                        original_exception=e
                    ) from e

        if config.static_fields:
            schema_data.update(config.static_fields)
        
        return schema_data

    def _validate_list(self, processed_data_list: List[Dict], SchemaClass: Type[BaseModel], config: SchemaConfig) -> List[BaseModel]:
        """
        Validates a list of schema-ready dictionaries against the target schema.

        This method uses `pydantic.TypeAdapter` to validate the entire list
        in a single, efficient operation, which is more performant than
        iterating and validating each item individually.

        Args:
            processed_data_list: A list of dictionaries, where each dictionary
                has been prepared by `_prepare_item_data`.
            SchemaClass: The target Pydantic `BaseModel` class for validation.
            config: The `SchemaConfig`, used for enriching error messages.

        Returns:
            A list of validated Pydantic `BaseModel` instances.
        """
        adapter = TypeAdapter(List[SchemaClass])
        try:
            return adapter.validate_python(processed_data_list)
        except ValidationError as e:
            raise app_exc.TypeValidationFailure.create(
                code=enums.ValidationCode.INVALID_SCHEMA_DATA,
                message=f"Data failed validation for a list of '{config.schema_name}'.",
                details={"schema_name": config.schema_name, "validation_errors": e.errors()},
                original_exception=e
            ) from e

    #-----------------------------------------------------
    # helper method overridable hook methods
    #-----------------------------------------------------


    def _fetch_schema(self, schema_name: str, build=False) -> Type[BaseModel]:

        """
        Fetch the schema from the registry.
        This handles both direct Pydantic Model classes and those wrapped in FactoryEntry.
        """
        # Use build=False to prevent instantiation if it's a FactoryEntry
        SchemaItem : Union[Type[BaseModel] , FactoryEntry[BaseModel]] = self.pydantic_manager.get(schema_name, build=False)

        if issubclass(SchemaItem, BaseModel):
            return SchemaItem
        
        if isinstance(SchemaItem, FactoryEntry):
            # If it's a FactoryEntry, the 'factory' attribute holds the class we registered
            return SchemaItem.factory

        else:
            raise app_exc.RegistryConfigInvalidError(
                code=enums.RegistryCode.FACTORY_INVALID,
                message=f"{self.__class__.__name__} nee a subclass of pydantic BaseModel or similar kind of model that has model_validate method implemented and serialize the data but provided {type(SchemaItem).__name__}.",
                details={"expected_type": BaseModel, "provided_type": type(SchemaItem)}
            )

    def _build_schema(self, SchemaClass: Type[BaseModel], data: dict) -> BaseModel:
        """
        build the schema using the give schema BaseModel class.

        """
        return SchemaClass.model_validate(data)


    #-----------------------------------------------------

    def process(self, *, data: Any, config: SchemaConfig, context: IAdapterInput) -> BaseModel | List[BaseModel]:
        try:
            # TypeValidator needs to be imported or handled
            from PyNast.ResponseAdapter.transformers.typing import TypeValidator
            TypeValidator.validate(data, config.expects) # Assuming TypeValidator is needed and can be resolved

            try:
                # fetch the schema using the hook method.
                SchemaClass: Type[BaseModel] = self._fetch_schema(config.schema_name, build=False)
                
            except app_exc.RegistryItemNotFoundError as e:
                raise app_exc.SectionBuilderError.create(
                    code=enums.SectionBuilderCode.SCHEMA_NOT_FOUND_IN_REGISTRY,
                    message=f"Schema '{config.schema_name}' not found in registry {self.pydantic_manager}.",
                    details={"schema_name": config.schema_name},
                    original_exception=e
                ) from e

            if config.is_list:
                if not isinstance(data, list):
                    raise TypeError(f"Expected a list for is_list=True, but got {type(data).__name__}.")
                prepared_list = [self._prepare_item_data(item, config) for item in data]
                return self._validate_list(prepared_list, SchemaClass, config)
            
            else:
                prepared_data = self._prepare_item_data(data, config)
                try:
                    return self._build_schema(SchemaClass, prepared_data)
                except ValidationError as e:
                    rich.print(f"schema '{SchemaClass.__name__}' incoming data: {prepared_data}")
                    raise app_exc.TypeValidationFailure.create(
                        code=enums.ValidationCode.INVALID_SCHEMA_DATA,
                        message=f"Data failed validation against domain schema '{config.schema_name}'.",
                        details={"schema_name": config.schema_name, "validation_errors": e.errors()},
                        original_exception=e
                    ) from e
        
        except app_exc.ResponseAdapterError:
            raise # Let our own standard errors pass through
        
        except Exception as e:

            e_msg = "Root Cause: " + str(e)
            
            
            raise app_exc.SectionBuilderError.create(
                code=enums.SectionBuilderCode.GENERIC_BUILD_FAILURE,
                message="An unexpected error occurred during the schema processing phase.\n" + e_msg,
                details={"component": f"{self.__class__.__name__}", "schema_name": config.schema_name},
                original_exception=e
            ) from e
