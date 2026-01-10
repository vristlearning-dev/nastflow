from __future__ import annotations
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Type, TypeVar

# Define a generic TypeVar that represents any Pydantic model. This will be our
# flexible, type-safe return type for the build process.
from pydantic import BaseModel
AnyDisplaySection = TypeVar("AnyDisplaySection", bound=BaseModel)


if TYPE_CHECKING:
    from .profile_models import SectionConfig
    from PyNast.ResponseAdapter.adapter.interfaces import IAdapterInput
    from PyNast.ResponseAdapter.adapter.context import SectionContext
    from PyNast.ResponseAdapter.profiles.v3.profile_models import SchemaConfig, ViewConfig
    from typing import Any, Dict, List


class ISchemaProcessor(ABC):
    """
    Defines the contract for a Schema Processor strategy.

    The Schema Processor is the final, critical step within a single data
    provider pipeline. Its sole responsibility is to take raw data that has
    already been resolved and transformed, and map it into a validated

    Pydantic domain model, as defined by a `SchemaConfig`.

    This component acts as the bridge between unstructured data and the
    application's type-safe, structured domain models.
    """
    @abstractmethod
    def process(
        self,
        *,
        data: Any,
        config: SchemaConfig,
        context: IAdapterInput
    ) -> BaseModel | List[BaseModel]:
        """
        Processes raw data according to a schema config, producing a model.

        Args:
            data: The raw data payload to be processed.
            config: The `SchemaConfig` that contains the rules for processing,
                including the target `schema_name`, the `data_mapping` rules,
                and the `is_list` flag.
            context: The adapter input context, providing access to broader
                application state if needed by advanced implementations.

        Returns:
            An instantiated Pydantic `BaseModel` or a `List[BaseModel]` if
            the `is_list` flag was set in the configuration.
        """
        pass


class IViewAssembler(ABC):
    """
    Defines the contract for a View Assembler strategy.

    The View Assembler is the final step in the V3 data processing pipeline
    before final validation. Its sole responsibility is to take the collection
    of validated domain models produced by all data providers and assemble them
    into a single dictionary that matches the structure of the target
    `DisplaySection` view model.

    This component is driven by the `ViewConfig` and its `field_mapping`,
    which explicitly declares how to map the outputs of the named providers
    to the fields of the final view.
    """
    @abstractmethod
    def assemble(
        self,
        *,
        provider_outputs: Dict[str, BaseModel | List[BaseModel]],
        config: ViewConfig
    ) -> Dict[str, Any]:
        """
        Assembles the final data dictionary for the DisplaySection view model.

        This method uses the `field_mapping` from the `ViewConfig` to correctly
        place the domain models into the final dictionary structure.

        Args:
            provider_outputs: A dictionary where keys are the logical names of the
                data providers (e.g., "user_provider", "metrics_provider") and
                values are the validated Pydantic models (or lists of models)
                they produced.
            config: The `ViewConfig` for the target section, which contains the
                `field_mapping` that drives the assembly process.

        Returns:
            A dictionary mapping field names of the final `DisplaySection`
            to the corresponding data, ready for final validation.

        Example:
        
        ```
        
            Given `provider_outputs`:
            {
                "user_provider": UserProfile(name="John"),
                "metrics_provider": KpiMetrics(health=0.95)
            }

            And a `config.field_mapping`:
            {
                "summary": "user_provider",
                "kpis": "metrics_provider"
            }

            This method should return:
            {
                "summary": UserProfile(name="John"),
                "kpis": KpiMetrics(health=0.95)
            }
        ```
        """
        pass


class ISectionBuildStrategy(ABC):
    """
    Defines the contract for the master orchestrator of a V3 section build.

    An implementation of this interface is responsible for executing the
    entire end-to-end process for building a single `DisplaySection` based
    on a `SectionConfig`. It directs the flow of data from initial
    resolution through final validation.

    The typical execution flow is:
    1.  Iterate through the `data_providers` defined in the `SectionConfig`.
    2.  For each provider, execute the full pipeline:
        - Resolve raw data using the appropriate resolver.
        - Run the data through the transformer pipeline.
        - Process the result with the `ISchemaProcessor` to get a domain model.
    3.  Collect all resulting domain models.
    4.  Invoke the `IViewAssembler` to assemble the final view dictionary.
    5.  Perform the final validation against the provided `validator_union`.
    """
    @abstractmethod
    def build_section(
        self,
        *,
        section_config: SectionConfig,
        ctx: SectionContext,
        validator_union: Type[AnyDisplaySection] # The dynamic DisplaySection union
    ) -> AnyDisplaySection:
        """
        Orchestrates the entire build process for a single V3 section.

        Args:
            section_config: The complete configuration for the section to be built.
            ctx: The context object providing access to the section builder
                component and its application response and other shared data.
            validator_union: The Pydantic `Union` of all possible
                `DisplaySection` models that can be built. This is used for
                the final, type-safe validation of the assembled view.

        Returns:
            A fully populated and validated `DisplaySection` instance.
        """
        pass
