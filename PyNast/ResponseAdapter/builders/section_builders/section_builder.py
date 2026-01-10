
# PyNast/ResponseAdapter/builders/section_builder.py
#
# REFACFTORED FOR V3 EXCEPTION SYSTEM & CONFIGURATION-FIRST DESIGN
#
# This module implements the V3 SectionBuilder, which validates a complete
# SectionConfig object and then delegates orchestration to a V3 strategy.
#
from __future__ import annotations
import logging
from typing import Optional, Type, TYPE_CHECKING

from .base_builder import ISectionBuilder
from PyNast.ResponseAdapter.adapter.interfaces import IAdapterInput
from PyNast.ResponseAdapter.models import AnyDisplaySection
from PyNast.ResponseAdapter.profiles import profile_models as pm
from PyNast.ResponseAdapter.profiles import ISectionBuildStrategy
from PyNast.ResponseAdapter import registries as reg

# --- V3 EXCEPTION IMPORTS ---
from PyNast.ResponseAdapter.exc import exc as app_exc
from PyNast.ResponseAdapter.exc import exc_enum as enums
from PyNast.ResponseAdapter.exc.decorators import handle_builder_errors
# --- END V3 IMPORTS ---

if TYPE_CHECKING:
    from PyNast.ResponseAdapter.registries.v2.store import RegistryManager
    from PyNast.ResponseAdapter.adapter.context import SectionContext
    type ResolverRegistry = RegistryManager
    type TransformerRegistry = RegistryManager
    type SchemaRegistry = RegistryManager


logger = logging.getLogger(__name__)

class SectionBuilder(ISectionBuilder):
    """
    A V3-powered, configuration-first builder that constructs a DisplaySection.
    
    It validates a complete SectionConfig object via its `with_config` method
    and then delegates the actual build orchestration to an injected V3
    ISectionBuildStrategy.
    """
    def __init__(self, ctx: SectionContext, *, 
                 build_strategy: ISectionBuildStrategy,
                 resolver_registry: ResolverRegistry,
                 transformer_registry: TransformerRegistry,
                 schema_registry: SchemaRegistry

                 ):
        self.ctx = ctx
        self.build_strategy = build_strategy

        self.resolver_registry = resolver_registry
        self.transformer_registry = transformer_registry
        self.schema_registry = schema_registry
        
        self.reset()

    @handle_builder_errors
    def with_config(self, section_config: pm.SectionConfig) -> "SectionBuilder":
        """Validates the entire V3 SectionConfig object and stores it."""
        logger.info(f"Configuring SectionBuilder for section '{section_config.section_name}'.")
        self._validate_section_config(section_config)
        self._section_config = section_config

        logger.info(f"SectionBuilder configuration details: {section_config}")
        return self

    def _validate_section_config(self, config: pm.SectionConfig):
        """
        Orchestrates the validation of all providers within the config.
        """
        logger.info(f"Validating configuration for section '{config.section_name}'...")
        if not config.data_providers:
            raise app_exc.ProfileConfigError.create(
                code=enums.ProfileConfigCode.SECTION_CONFIG_INVALID,
                message=f"SectionConfig '{config.section_name}' must have at least one data provider.",
                details={"section_name": config.section_name}
            )

        for name, provider_config in config.data_providers.items():
            self._validate_provider_resolvers(name, provider_config, config.section_name)
            self._validate_provider_transformers(name, provider_config, config.section_name)
            self._validate_provider_schema(name, provider_config, config.section_name)

    def _validate_provider_resolvers(self, name: str, provider_config: pm.DataProviderConfig, section_name: str):
        """Validates the resolver configuration for a single data provider."""
        resolver_name = provider_config.resolver.resolver_name
        logger.info(f"Validating resolver '{resolver_name}' for provider '{name}'.")
        try:
            # logger.debug(f"Available resolvers: {self.resolver_registry.list_all()}")
            self.resolver_registry.get(resolver_name)
        except app_exc.RegistryItemNotFoundError as e:
            raise app_exc.ProfileConfigError.create(
                code=enums.ProfileConfigCode.RESOLVER_CONFIG_INVALID,
                message=f"In provider '{name}', the resolver '{resolver_name}' is not registered.",
                details={
                    "section_name": section_name,
                    "provider_name": name,
                    "resolver_name": resolver_name
                }
            ) from e

    def _validate_provider_transformers(self, name: str, provider_config: pm.DataProviderConfig, section_name: str):
        """Validates the transformer pipeline for a single data provider."""
        logger.info(f"Validating transformer pipeline for provider '{name}' & transformers {provider_config.transformer_pipeline}")
        if provider_config.transformer_pipeline:
            for transformer in provider_config.transformer_pipeline:
                transformer_name = transformer.transformer_name
                logger.info(f"Validating transformer '{transformer_name}' for provider '{name}'.")
                try:
                    self.transformer_registry.get(transformer_name)
                except app_exc.RegistryItemNotFoundError as e:
                    raise app_exc.ProfileConfigError.create(
                        code=enums.ProfileConfigCode.TRANSFORMER_CONFIG_INVALID,
                        message=f"In provider '{name}', the transformer '{transformer_name}' is not registered.",
                        details={
                            "section_name": section_name,
                            "provider_name": name,
                            "transformer_name": transformer_name
                        }
                    ) from e

    def _validate_provider_schema(self, name: str, provider_config: pm.DataProviderConfig, section_name: str):
        """Validates the schema configuration for a single data provider."""
        schema_name = provider_config.schema_config.schema_name
        logger.info(f"Validating schema '{schema_name}' for provider '{name}'.")
        try:
            self.schema_registry.get(schema_name, build= False)
        except app_exc.RegistryItemNotFoundError as e:
            raise app_exc.ProfileConfigError.create(
                code=enums.ProfileConfigCode.SCHEMA_CONFIG_INVALID,
                message=f"In provider '{name}', the schema '{schema_name}' is not registered.",
                details={
                    "section_name": section_name,
                    "provider_name": name,
                    "schema_name": schema_name
                }
            ) from e

    @handle_builder_errors
    def build(self, *, validator_union: Type[AnyDisplaySection]) -> AnyDisplaySection:
        """
        Delegates the build process to the injected V3 build strategy,
        passing along the dynamic validator union.
        """
        if not self._section_config:
            raise app_exc.SectionBuilderError.create(
                code=enums.SectionBuilderCode.INITIALIZATION_FAILURE,
                message="Builder was not configured. Call `with_config()` before `build()`."
            )

        logger.info(f"Handing off build for section '{self._section_config.section_name}' to V3 strategy.")
        logger.info(f"Delegating to strategy: {self.build_strategy.__class__.__name__}")
        
        # The build strategy now receives the complete, validated V3 config object
        # and the dynamic validator union for final model validation.
        return self.build_strategy.build_section(
            section_config=self._section_config,
            ctx=self.ctx,
            validator_union=validator_union
        )

    def reset(self) -> None:
        """Resets the stored configuration for the next build operation."""
        self._section_config: Optional[pm.SectionConfig] = None
