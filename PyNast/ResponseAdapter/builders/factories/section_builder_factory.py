from __future__ import annotations
from typing import Type, TypeVar, Generic, Optional, TYPE_CHECKING

from PyNast.core.mixins import DIInjectMixin
from PyNast.core.services.locator import ServiceLocator
from PyNastArbiter.config.keys import CoreServices, RegistryManagers

from PyNast.ResponseAdapter.adapter.interfaces import IAdapterInput
from PyNast.ResponseAdapter.builders.section_builders.base_builder import ISectionBuilder
from PyNast.ResponseAdapter.builders.section_builders.section_builder import SectionBuilder
from PyNast.ResponseAdapter.profiles.v3.section_build_strategy import DefaultSectionBuildStrategy
from PyNast.ResponseAdapter.profiles.v3.schema_processor import DefaultSchemaProcessor
from PyNast.ResponseAdapter.profiles.v3.view_assembler import DefaultViewAssembler
from PyNast.ResponseAdapter.profiles.v3.interfaces import (
    ISectionBuildStrategy,
    ISchemaProcessor,
    IViewAssembler,
)

if TYPE_CHECKING:
    from PyNast.ResponseAdapter.registries.v2.service import RegistryService
    from PyNast.ResponseAdapter.profiles.v3.section_build_strategy import TransformerRegistry, ResolverRegistry

# Define TypeVars for generics
BuilderT = TypeVar("BuilderT", bound=ISectionBuilder, covariant=True)
StrategyT = TypeVar("StrategyT", bound=ISectionBuildStrategy)




class SectionBuilderFactory(DIInjectMixin, Generic[BuilderT, StrategyT]):
    """
    A "smart" factory that creates fully-configured instances of the
    V3 SectionBuilder. It acts as the Composition Root for the builder and its strategies,
    resolving all necessary dependencies from the service locator.
    """
    def __init__(self, locator: ServiceLocator):
        """
        Initializes the factory with the service locator from which it will
        resolve dependencies.
        """
        # Inject the locator into the factory instance itself via the mixin
        self.set_locator(locator)

    def create(self, adapter_input: IAdapterInput) -> BuilderT:
        """
        Resolves the pre-configured build strategy and necessary validation
        registries from the container, then creates a SectionBuilder instance.
        """
        # 1. Resolve the main RegistryService.
        registry_service: RegistryService = self.get_dependency("REGISTRY_SERVICE")

        # 2. Get the manager for build strategies.
        build_strategy_manager = registry_service.get_manager("BUILD_STRATEGIES")
        
        # 3. Resolve the default build strategy. The manifest has already defined
        #    how to construct it and all its nested dependencies.
        build_strategy: ISectionBuildStrategy = build_strategy_manager.get("DefaultSectionBuildStrategy")

        # 4. Resolve the separate registries needed ONLY for the builder's own
        #    pre-validation steps (which are separate from the strategy's dependencies).
        resolver_manager = registry_service.get_manager("RESOLVERS")
        transformer_manager = registry_service.get_manager("TRANSFORMERS")
        pydantic_manager = registry_service.get_manager("PYDANTIC_MODELS")
        
        # 5. Create the builder, injecting the fully-formed strategy and validation registries.
        return SectionBuilder(
            ctx=adapter_input,
            build_strategy=build_strategy,
            resolver_registry=resolver_manager,
            transformer_registry=transformer_manager,
            schema_registry=pydantic_manager
        )