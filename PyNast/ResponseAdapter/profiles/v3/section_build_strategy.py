from __future__ import annotations
from typing import TYPE_CHECKING, Dict, Any, List, Type, overload
from pydantic import BaseModel, ValidationError, TypeAdapter
from PyNast.ResponseAdapter.exc import exc as app_exc, exc_enum as enums
from PyNast.ResponseAdapter.transformers.typing import TypeValidator
from PyNast.ResponseAdapter import registries as reg



from .interfaces import (
    ISectionBuildStrategy,
    ISchemaProcessor,
    IViewAssembler
)

if TYPE_CHECKING:
    from pydantic import BaseModel
    from .profile_models import SectionConfig, DataProviderConfig, TransformerConfig
    from PyNast.ResponseAdapter.adapter.interfaces import IAdapterInput
    from PyNast.ResponseAdapter.profiles.v3.interfaces import AnyDisplaySection
    from PyNast.ResponseAdapter.resolvers.resolver_base import BaseResolver
    from PyNast.ResponseAdapter.transformers import ITransformer
    from PyNast.ResponseAdapter.adapter.context import SectionContext
    from PyNast.ResponseAdapter.registries.v2.store import RegistryManager

    type ResolverRegistry = RegistryManager
    type TransformerRegistry = RegistryManager


class DefaultSectionBuildStrategy(ISectionBuildStrategy):
    """
    The default implementation of the master orchestration strategy.

    This class directs the build process for a single V3 section by executing
    the full data provider pipeline for each provider defined in the config.
    It uses a dependency injection pattern, receiving the core strategy
    components (`ISchemaProcessor`, `IViewAssembler`) and registries in its
    constructor.

    Execution Flow:
    1.  Iterates through each `DataProviderConfig` in `section_config.data_providers`.
    2.  For each provider, it calls `_run_provider_pipeline` to get the raw data.
    3.  It then passes this data to the injected `_schema_processor` to produce
        a validated Pydantic domain model.
    4.  After all providers have run, it passes the collected dictionary of
        domain models to the injected `_view_assembler`.
    5.  Finally, it validates the dictionary returned by the assembler against
        the provided `validator_union` to produce the final `DisplaySection`.
    """




    def __init__(
        self,
        schema_processor_registry: RegistryManager,
        view_assembler_registry: RegistryManager,
        resolver_registry: ResolverRegistry,
        transformer_registry: TransformerRegistry,
        default_schema_processor_key: str = "DefaultSchemaProcessor",
        default_view_assembler_key: str = "DefaultViewAssembler"
    ):
        self._schema_processor_registry = schema_processor_registry
        self._view_assembler_registry = view_assembler_registry
        self._resolver_registry = resolver_registry
        self._transformer_registry = transformer_registry
        
        self._default_schema_processor_key = default_schema_processor_key
        self._default_view_assembler_key = default_view_assembler_key



    def build_section(
        self,
        *,
        section_config: SectionConfig,
        ctx: SectionContext,
        validator_union: Type[AnyDisplaySection]
    ) -> AnyDisplaySection:
        
        # Resolve Strategies (Dynamic Lookup)
        # Future: Allow section_config to override these keys
        import rich
        rich.print(f"All Registered Schemas Processor: {self._schema_processor_registry.list_all()}")
        rich.print(f"All Registered View Assemblers: {self._view_assembler_registry.list_all()}")


        
        view_assembler = self._view_assembler_registry.get(self._default_view_assembler_key)

        # 1. Run all data provider pipelines
        domain_model_outputs: Dict[str, BaseModel | List[BaseModel]] = {}
        for provider_name, provider_config in section_config.data_providers.items():
            schema_processor_key = provider_config.schema_config.processor_name
            schema_processor = self._schema_processor_registry.get(schema_processor_key)
            rich.print(f"Schema Processor {schema_processor_key} for provider {provider_name}: {schema_processor}")
            try:
                provider_data = self._run_provider_pipeline(
                    provider_name,
                    provider_config,
                    ctx
                )
                
                domain_model = schema_processor.process(
                    data=provider_data,
                    config=provider_config.schema_config,
                    context=ctx
                )
                domain_model_outputs[provider_name] = domain_model

            except app_exc.ResponseAdapterError as e:
                # Enrich our standard errors with the provider context and re-raise
                details = e.details if e.details else {}
                details["provider_name"] = provider_name
                raise e

            except Exception as e:
                # Wrap unknown exceptions in a standard error
                raise app_exc.SectionBuilderError.create(
                    code=enums.SectionBuilderCode.GENERIC_BUILD_FAILURE,
                    message=f"An unexpected error occurred in data provider '{provider_name}'.",
                    details={"provider_name": provider_name},
                    original_exception=e
                ) from e

        # 2. Assemble the final view
        try:
            final_data = view_assembler.assemble(
                provider_outputs=domain_model_outputs,
                config=section_config.view
            )
        except app_exc.ResponseAdapterError:
            raise # Let our own standard errors pass through
        except Exception as e:
            raise app_exc.SectionBuilderError.create(
                code=enums.SectionBuilderCode.GENERIC_BUILD_FAILURE,
                message="An unexpected error occurred during the view assembly step.",
                details={"component": "DefaultViewAssembler"},
                original_exception=e
            ) from e

        # 3. Add discriminator and validate the final DisplaySection
        final_data['view_type'] = section_config.view.view_type

        try:
            section = TypeAdapter(validator_union).validate_python(final_data)
            return section
        except ValidationError as e:
            # Translate Pydantic error into our standard validation failure
            raise app_exc.TypeValidationFailure.create(
                code=enums.ValidationCode.INVALID_SCHEMA_DATA,
                message=f"Final assembled data failed validation for view_type '{section_config.view.view_type}'.\nRoot Cause: {str(e)}",
                details={"view_type": section_config.view.view_type, "validation_errors": e.errors()},
                original_exception=e
            ) from e
        except Exception as e:
            # Safety net for any other validation error
            raise app_exc.SectionBuilderError.create(
                code=enums.SectionBuilderCode.GENERIC_BUILD_FAILURE,
                message=f"An unexpected error occurred during final validation for view_type '{section_config.view.view_type}'." + str(e),
                details={"view_type": section_config.view.view_type},
                original_exception=e
            ) from e

    def _run_provider_pipeline(self, provider_name: str, config: DataProviderConfig, ctx: SectionContext) -> Any:
        """
        Executes the (Resolve -> Transform) stages for a single data provider.

        This method orchestrates the initial part of the pipeline, responsible
        for fetching the raw data and running it through all configured
        transformation steps before it's passed to the schema processor.

        Args:
            provider_name: The logical name of the provider, used for context
                in error messages.
            config: The `DataProviderConfig` for the specific provider.
            ctx: The context object for the section builder and its strategy..

        Returns:
            The transformed data, ready for schema processing.
        """
        resolved_data = self._run_resolver(provider_name, config, ctx)
        transformed_data = self._run_transformer_pipeline(
            input_data=resolved_data,
            transformers=config.transformer_pipeline,
            context=ctx
        )
        return transformed_data

    def _run_resolver(self, provider_name: str, config: DataProviderConfig, ctx: SectionContext) -> Any:
        """
        Instantiates and executes the appropriate data resolver.

        Looks up the resolver class in the registry, instantiates it with the
        correct configuration and context, and calls its `resolve()` method.

        Args:
            provider_name: The name of the provider for error context.
            config: The `DataProviderConfig` containing the resolver config.
            ctx: The context object for the section builder and its strategy..

        Returns:
            The raw, unresolved data fetched by the resolver.
        """
        try:
            ResolverClass: Type[BaseResolver] = self._resolver_registry.get(
                config.resolver.resolver_name)
            
            kwargs: Dict[str, Any] = config.resolver.resolver_kwargs or {}
            resolver_instance = ResolverClass(config.data_source, ctx.internal_response, **kwargs)
            return resolver_instance.resolve()

        except app_exc.RegistryItemNotFoundError as e:
            raise app_exc.ProfileConfigError.create(
                code=enums.ProfileConfigCode.RESOLVER_CONFIG_INVALID,
                message=f"Resolver '{config.resolver.resolver_name}' is not registered.",
                details={"provider_name": provider_name, "resolver_name": config.resolver.resolver_name},
                original_exception=e
            ) from e

        except app_exc.ResponseAdapterError as e:
            # Re-raise known, specific exceptions from our system, adding context.
            details = e.details if e.details else {}
            details["provider_name"] = provider_name
            
            raise e

        except Exception as e:
            # Wrap unknown exceptions in a detailed, specific error.
            raise app_exc.SectionBuilderError.create(
                code=enums.SectionBuilderCode.GENERIC_BUILD_FAILURE,
                message=f"An unexpected error occurred while running resolver '{config.resolver.resolver_name}'.",
                details={
                    "provider_name": provider_name,
                    "resolver_name": config.resolver.resolver_name,
                },
                original_exception=e
            ) from e

    def _run_transformer_pipeline(self, input_data: Any, transformers: List[TransformerConfig], context: SectionContext) -> Any:
        """
        Executes the full data transformation pipeline for a provider.

        Iterates through the list of configured transformers, validating the
        data type contract (`consumes` and `produces`) at each step.

        Args:
            input_data: The initial data from the resolver.
            transformers: A list of `TransformerConfig` objects.
            context: The context object for the section builder and its strategy.

        Returns:
            The final data after all transformations have been applied.
        """
        current_data = input_data
        if not transformers:
            return current_data

        for i, step in enumerate(transformers):
            try:
                TypeValidator.validate(current_data, step.consumes)
                
                try:
                    TransformerClass = self._transformer_registry.get(step.transformer_name)
                except app_exc.RegistryItemNotFoundError as e:
                    raise app_exc.ProfileConfigError.create(
                        code=enums.ProfileConfigCode.TRANSFORMER_CONFIG_INVALID,
                        message=f"Transformer '{step.transformer_name}' is not registered.",
                        details={"transformer_name": step.transformer_name, "pipeline_step": i},
                        original_exception=e
                    ) from e

                transformer_instance = TransformerClass(step)
                current_data = transformer_instance.execute(current_data, context)
                print(f"Transformer {type(transformer_instance)} transformed Current Data: {current_data} as type: {type(current_data)}")
                TypeValidator.validate(current_data, step.produces)
                
            except app_exc.ResponseAdapterError as e:
                # Add context to our own standard errors and re-raise
                
                details = e.details if e.details else {}
                details["transformer_name"] = step.transformer_name
                details["pipeline_step"] = i
                
                raise e
            
            except Exception as e:
                # Wrap unknown exceptions in a standard error
                raise app_exc.TransformationError.create(
                    code=enums.TransformationCode.TRANSFORMATION_FAILURE,
                    message=f"An unexpected error occurred in pipeline step {i} ('{step.transformer_name}').",
                    details={"pipeline_step": i, "transformer_name": step.transformer_name},
                    original_exception=e
                ) from e
        return current_data
