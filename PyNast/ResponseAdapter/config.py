from __future__ import annotations
from typing import TYPE_CHECKING, TypedDict, Callable, Optional, Any
from PyNast.core.services.locator import ServiceLocator, Lifetime
from enum import Enum

import logging

logger = logging.getLogger(__name__)

ADAPTER_SERVICE_LOCATOR: ServiceLocator | None = None
"""
Service locator instance for the ResponseAdapterService. This serves as a centralized
registry for resolving dependencies related to the ResponseAdapterService.
"""

ADAPTER_COMP_KEYS = Enum('ADAPTER_COMP_KEYS', [
    'PROFILE_FETCHER',
    'SECTION_BUILDER_FACTORY',
    'DISPLAY_SECTION_ASSEMBLER',
    'METADATA_ENRICHER',
    'ERROR_TRANSLATOR',
    'RESPONSE_ADAPTER',
    'RESPONSE_PROFILE_REGISTRY'
])


class LocatorConfigDict(TypedDict):
    """
    Typed dictionary for configuring services in the ServiceLocator.
    Attributes:
        key (ADAPTER_COMP_KEYS): The unique identifier for the service.
        factory (Callable[..., object]): A factory function to create the service instance.
        lifetime (Lifetime): The lifetime scope of the service (e.g., singleton, transient).
    """
    key: ADAPTER_COMP_KEYS
    factory: Callable[..., object]
    lifetime: Lifetime



def adapter_service_locator(global_locator: bool = True) -> ServiceLocator:
    """
    Creates and returns a ServiceLocator configured for the ResponseAdapterService.

    Returns:
        ServiceLocator: The configured service locator.
    """

    if global_locator:
        global ADAPTER_SERVICE_LOCATOR

        if ADAPTER_SERVICE_LOCATOR is not None:
            return ADAPTER_SERVICE_LOCATOR

        ADAPTER_SERVICE_LOCATOR = ServiceLocator()
        return ADAPTER_SERVICE_LOCATOR
    
    locator = ServiceLocator()

 
    return locator

def configure_response_profile_registry(locator: Optional[ServiceLocator]=None) -> LocatorConfigDict:
    """
    Configures the ResponseProfileRegistry with its dependencies.
    """
    from .registries import ResponseProfileRegistry
    
    # ResponseProfileRegistry has no dependencies for now
    _factory = lambda: ResponseProfileRegistry()
    
    return {
        'key': ADAPTER_COMP_KEYS.RESPONSE_PROFILE_REGISTRY,
        'factory': _factory,
        'lifetime': Lifetime.SINGLETON
    }


def configure_profile_fetcher(locator: Optional[ServiceLocator]=None) -> LocatorConfigDict:
    """
    Configures the ProfileFetcher with its dependencies.
    """
    from .adapter.adapter import ProfileFetcher
    from .registries import ResponseProfileRegistry

    # Use the provided locator or fall back to the global one.
    _locator = locator or adapter_service_locator(global_locator=True)

    def _profile_fetcher_factory() -> ProfileFetcher:
        """Factory function to create a ProfileFetcher instance."""
        profile_registry = _locator.resolve(ADAPTER_COMP_KEYS.RESPONSE_PROFILE_REGISTRY) # ignore type
        
        if not isinstance(profile_registry, ResponseProfileRegistry):
            raise TypeError(
                f"Resolved dependency for ProfileFetcher is not a ResponseProfileRegistry. "
                f"Got: {type(profile_registry).__name__}"
            )

        return ProfileFetcher(response_profile_registry=profile_registry)
    
    return {
        'key': ADAPTER_COMP_KEYS.PROFILE_FETCHER,
        'factory': _profile_fetcher_factory,
        'lifetime': Lifetime.SINGLETON
    }


    

def configure_error_translator(locator: Optional[ServiceLocator]=None) -> LocatorConfigDict:
    """
    Configures the ErrorTranslator with its dependencies.
    """
    from .adapter.adapter import ErrorTranslator
    
    # ErrorTranslator has now dependencies for now
    _factory = lambda: ErrorTranslator()
    
    return {
        'key': ADAPTER_COMP_KEYS.ERROR_TRANSLATOR,
        'factory': _factory,
        'lifetime': Lifetime.SINGLETON
    }

def configure_metadata_enricher(locator: Optional[ServiceLocator]=None) -> LocatorConfigDict:
    """
    Configures the MetadataEnricher with its dependencies.
    """
    from .adapter.adapter import MetadataEnricher
    
    # MetadataEnricher has now dependencies for now
    _factory = lambda: MetadataEnricher()
    
    return {
        'key': ADAPTER_COMP_KEYS.METADATA_ENRICHER,
        'factory': _factory,
        'lifetime': Lifetime.SINGLETON
    }


def configure_section_builder_factory(locator: Optional[ServiceLocator]=None) -> LocatorConfigDict:
    """
    Configures the SectionBuilderFactory with its dependencies.
    """
    
    from .builders import SectionBuilderFactory
    
    # DisplaySectionAssembler depends on ResponseProfileRegistry
    _factory = lambda: SectionBuilderFactory()
    
    return {
        'key': ADAPTER_COMP_KEYS.SECTION_BUILDER_FACTORY,
        'factory': _factory,
        'lifetime': Lifetime.SINGLETON
    }

    
def configure_display_section_assembler(locator: Optional[ServiceLocator]=None) -> LocatorConfigDict:
    """
    Configures the DisplaySectionAssembler with its dependencies.
    """
    from .adapter.adapter import DisplaySectionAssembler
    from .builders import SectionBuilderFactory
    
    _locator = locator or adapter_service_locator(global_locator=True)

    def _display_section_assembler_factory() -> DisplaySectionAssembler:
        """Factory function that creates a DisplaySectionAssembler instance."""
        section_builder_factory = _locator.resolve(ADAPTER_COMP_KEYS.SECTION_BUILDER_FACTORY)

        if not isinstance(section_builder_factory, SectionBuilderFactory):
            raise TypeError(
                f"Resolved dependency for DisplaySectionAssembler is not a SectionBuilderFactory. "
                f"Got: {type(section_builder_factory).__name__}"
            )

        return DisplaySectionAssembler(section_builder_factory)
    
    return {
        'key': ADAPTER_COMP_KEYS.DISPLAY_SECTION_ASSEMBLER,
        'factory': _display_section_assembler_factory,
        'lifetime': Lifetime.SINGLETON
    }







def config_response_adapter_service(locator: Optional[ServiceLocator]=None) -> None:
    """
    Configures the ResponseAdapterService singleton with necessary dependencies.

    Args:
        locator (ServiceLocator): The service locator to resolve dependencies.
    """
    from .services import ResponseAdapterService
    
    adapter_service = ResponseAdapterService.get_instance()

    # Resolve dependencies from the service locator
    _dependencies = {
        "response_profile_registry": ADAPTER_COMP_KEYS.RESPONSE_PROFILE_REGISTRY,
        "section_builder_factory": ADAPTER_COMP_KEYS.SECTION_BUILDER_FACTORY,
        "profile_fetcher": ADAPTER_COMP_KEYS.PROFILE_FETCHER,
        "section_assembler": ADAPTER_COMP_KEYS.DISPLAY_SECTION_ASSEMBLER,
        "metadata_enricher": ADAPTER_COMP_KEYS.METADATA_ENRICHER,
        "error_translator": ADAPTER_COMP_KEYS.ERROR_TRANSLATOR,
        
    }

    _dep_resolved = {} # type: dict[str, object]

    for key, value in _dependencies.items():
        if locator.has(value):
            _dep_instance = locator.resolve(value)
            _dep_resolved[key] = _dep_instance
            logger.debug(f"Resolved dependency for {key}: {value}")
        else:
            raise RuntimeError(f"Dependency {value} not found in ServiceLocator.")

    # Now configure the ResponseAdapterService with resolved dependencies
    # Note: Response adapter service will not be configured if there
    # i
    if adapter_service._is_configured:
        raise RuntimeError("ResponseAdapterService is already configured.")
    adapter_service.configure(**_dep_resolved) # type : ignore


    # Initialize the ResponseAdapter with its components
