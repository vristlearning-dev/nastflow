from __future__ import annotations
from typing import Any, Dict, Type, List
from pydantic import BaseModel
from glom import glom, GlomError

from .profile_models import ViewConfig
from ...registries.base import BaseRegistry
from .interfaces import IViewAssembler
from PyNast.ResponseAdapter.exc import exc as app_exc, exc_enum as enums


class DefaultViewAssembler(IViewAssembler):
    """
    The default implementation of the IViewAssembler interface.

    This assembler uses the `glom` library to perform powerful and flexible
    data extraction based on the `field_mapping` provided in the `ViewConfig`.
    It iterates through the mapping and uses each `source_path` to retrieve
    data from the `provider_outputs` dictionary, assigning the result to the
    `target_field` in the final view dictionary.
    """

    def assemble(
        self,
        *,
        provider_outputs: Dict[str, BaseModel | List[BaseModel]],
        config: ViewConfig
    ) -> Dict[str, Any]:
        """
        Assembles the final view dictionary using a glom-based mapping.

        Args:
            provider_outputs: A dictionary of validated Pydantic models from
                the data providers.
            config: The `ViewConfig` containing the `field_mapping`.

        Returns:
            A dictionary representing the data for the final view model.

        Raises:
            SectionBuilderError: If a `source_path` cannot be resolved or if
                an unexpected error occurs during assembly.
        """
        final_view = {}
        if not config.field_mapping:
            return final_view

        try:
            for target_field, source_path in config.field_mapping.items():
                try:
                    final_view[target_field] = glom(provider_outputs, source_path)
                except GlomError as e:
                    # Use the factory to raise a specific, standard error
                    raise app_exc.SectionBuilderError.create(
                        code=enums.SectionBuilderCode.VIEW_ASSEMBLY_FAILURE,
                        message=f"Failed to resolve source path '{source_path}' for target field '{target_field}'.",
                        details={"target_field": target_field, "source_path": source_path},
                        original_exception=e
                    ) from e
                    
        except app_exc.ResponseAdapterError:
            # Let our own known errors pass through
            raise
        except Exception as e:
            # Catch any other unexpected errors and wrap them
            raise app_exc.SectionBuilderError.create(
                code=enums.SectionBuilderCode.GENERIC_BUILD_FAILURE,
                message="An unexpected error occurred during the view assembly process.",
                details={"component": "DefaultViewAssembler"},
                original_exception=e
            ) from e
        
        return final_view

# DEPRECATED: This Registry class in redundant is not being used in the system.
class ViewAssemblerRegistry(BaseRegistry[str, IViewAssembler]):
    """Registry for managing IViewAssembler strategies."""
    _registry: Dict[str, Type[IViewAssembler]] = {}
