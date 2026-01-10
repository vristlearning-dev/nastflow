from __future__ import annotations
import logging
from typing import Any, Optional, TYPE_CHECKING

from PyNast.core.mixins import DIInjectMixin
from PyNast.core.services.locator import ServiceLocator

# Import the actual component classes
from PyNast.ResponseAdapter.adapter.adapter import (
    ProfileFetcher,
    DisplaySectionAssembler,
    MetadataEnricher,
    ErrorTranslator,
)
from PyNast.ResponseAdapter.builders.factories.section_builder_factory import SectionBuilderFactory

if TYPE_CHECKING:
    from PyNast.ResponseAdapter.registries.v2.service import RegistryService

logger = logging.getLogger(__name__)


class AdapterComponentFactory(DIInjectMixin):
    """
    A factory responsible for creating and configuring all core component
    instances for the Response Adapter system.

    It inherits DIInjectMixin to gain access to the ServiceLocator for
    resolving dependencies.
    """

    def __init__(self, locator: ServiceLocator, registry_service: Optional[RegistryService] = None):
        """
        Initializes the factory with the primary ServiceLocator and optionally
        a RegistryService.

        Args:
            locator: The ServiceLocator instance for the Response Adapter's internal scope.
            registry_service: An optional, pre-resolved RegistryService. If not provided,
                              it will be resolved from the locator.
        """
        self.locator = locator
        
        # Ensure the mixin's container is set for its own get_dependency calls
        self.set_locator(locator)

        # If registry_service is not provided, resolve it from the locator.
        self.registry_service: RegistryService = registry_service or self.get_dependency("REGISTRY_SERVICE")


    # --- Component Creation Methods ---

    def create_profile_fetcher(self) -> "ProfileFetcher":
        """Creates and returns a ProfileFetcher instance."""
        profile_manager = self.registry_service.get_manager("RESPONSE_ADAPTER_PROFILES")
        return ProfileFetcher(response_profile_registry=profile_manager)

    def create_section_builder_factory(self) -> "SectionBuilderFactory":
        """Creates and returns a SectionBuilderFactory instance."""
        # The factory itself needs the locator
        section_builder_factory = SectionBuilderFactory(locator=self.locator)
        
        # The factory needs to have its container set if it also resolves dependencies
        # section_builder_factory.get_dependency(self.locator)
        return section_builder_factory

    def create_display_section_assembler(self) -> "DisplaySectionAssembler":
        """Creates and returns a DisplaySectionAssembler instance."""
        section_builder_factory = self.create_section_builder_factory() # Resolve factory locally
        return DisplaySectionAssembler(builder_factory=section_builder_factory)

    def create_metadata_enricher(self) -> "MetadataEnricher":
        """Creates and returns a MetadataEnricher instance."""
        return MetadataEnricher()

    def create_error_translator(self) -> "ErrorTranslator":
        """Creates and returns an ErrorTranslator instance."""
        return ErrorTranslator()
