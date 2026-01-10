
"""
V3 Response Engine Configuration Models
======================================

This module defines the declarative configuration layer for the V3 Response Engine system in Response Adapter System.
It provides schema definitions for describing *response profiles* — which map backend data pipelines into
structured, validated, and UI-ready client responses.
"""

from __future__ import annotations
from typing import List, Dict, Any, Literal, Optional, Annotated, Union, TypeVar
from pydantic import BaseModel, Field, ConfigDict, field_validator

# Import the default validator union as a fallback
from PyNast.ResponseAdapter.models import AnyDisplaySection as DefaultAnyDisplaySection

T = TypeVar("T")

TaggedUnion = Annotated[BaseModel, Field(discriminator="view_type")]
# ---------------------------------------------------------------------------
# Reusable Components (common to Data Providers, Schema, and Resolver systems)
# ---------------------------------------------------------------------------

class DataSourceConfig(BaseModel):
    """
    Specifies the origin of the raw data for a pipeline.

    This model acts as the starting point for a `DataProvider` pipeline, telling the
    resolver where to begin its data extraction process within the broader application
    response context. It answers the "where" of data retrieval.
    """
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_default=True,
    )

    source: str = Field(
        ...,
        description=(
            "A logical identifier for the data's origin. This is typically a static string "
            "like 'response' or 'context', allowing the system to distinguish between "
            "different high-level data sources available during the request."
        )
    )
    path: str = Field(
        ...,
        description=(
            "A dot-notation string that specifies the precise location of the data within the `source`. "
            "It must start with 'self.', indicating that the path is relative to the `IAdapterInput` "
            "proxy object (e.g., 'self.payload.user_data'). This provides a safe and predictable "
            "way to access nested data structures."
        )
    )

    @field_validator('path')
    @classmethod
    def validate_path(cls, v: str) -> str:
        if not v.startswith('self.'):
            raise ValueError("path must start with 'self.'")
        return v


class ResolverConfig(BaseModel):
    """
    Defines the strategy for fetching raw data from a `DataSource`.

    This configuration specifies which 'resolver' component to use and how to configure it,
    effectively answering the 'how' of data retrieval for a `DataProvider`. It allows for
    pluggable fetching strategies (e.g., simple attribute access, database queries).
    """
    resolver_name: str = Field(
        ...,
        description=(
            "The unique, registered name of the `IResolver` strategy to be invoked. "
            "This name is used to look up the appropriate resolver class from the system's "
            "`DataSourceResolverRegistry`, enabling a plug-and-play architecture for data fetching."
        )
    )
    resolver_mode: Literal['sync', 'async'] = Field(
        'sync',
        description=(
            "Determines the execution mode of the resolver. 'sync' will call the standard "
            "`resolve()` method, while 'async' will call the `aresolve()` method, enabling "
            "asynchronous I/O operations for data fetching without blocking the main thread."
        )
    )
    resolver_kwargs: Dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "A dictionary of keyword arguments passed directly to the constructor of the selected "
            "resolver class. This allows for fine-grained, per-use configuration of a resolver's "
            "behavior, such as setting timeouts, specifying query parameters, or providing other "
            "contextual data needed for the fetch operation."
        )
    )



class TransformerConfig(BaseModel):
    """
    Defines a single, atomic step in a data transformation pipeline.

    Transformers are used to clean, reshape, or enrich data after it has been fetched by a
    resolver and before it is validated by a schema. Each transformer operates under a strict
    type contract to ensure pipeline integrity.
    """
    transformer_name: str = Field(
        ...,
        description=(
            "The unique, registered name of the `ITransformer` strategy to be used for this step. "
            "This name is used to look up the transformer class from the `ResponseIOTransformerRegistry`."
        )
    )
    consumes: str = Field(
        ...,
        description=(
            "A string identifier that declares the expected data type and format for the input of this "
            "transformation step (e.g., 'pandas.DataFrame', 'dict.records'). The engine uses this for "
            "runtime type validation, ensuring the integrity of the pipeline and providing a fail-fast mechanism."
        )
    )
    produces: str = Field(
        ...,
        description=(
            "A string identifier that declares the data type and format that this transformer will output. "
            "This contract is validated at the end of the step, ensuring that the next step in the pipeline "
            "(or the schema processor) receives data in the shape it expects."
        )
    )
    transformer_kwargs: Dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "A dictionary of keyword arguments passed to the constructor of the selected transformer. "
            "This allows for configuring the specific behavior of the transformation, such as specifying "
            "columns to drop, keys to rename, or aggregation functions to apply."
        )
    )



# ---------------------------------------------------------------------------
# Schema Configuration (Blueprint for SchemaProcessor)
# ---------------------------------------------------------------------------

class SchemaConfig(BaseModel):
    """
    The V3 Response System blueprint for transforming a raw data payload into a validated, domain-specific Pydantic model.

    This configuration is the sole responsibility of the `SchemaProcessor` strategy. It defines the contract for incoming data (`expects`),
    the target domain model to be created (`schema_name`), and the rules for how the data should be mapped, structured, and validated.
    
    """
    # --- Core Contract ---
    schema_name: str = Field(...,
        description="The registered name of the Pydantic domain model to be instantiated (e.g., \"DataFrameTableSchema\"). This class must be registered in the `SimpleSchemaRegistry` or `DBSchemaRegistry`.")
    
    expects: str = Field(...,
        description="A string identifier for the type contract of the incoming data (e.g., 'dict.records', 'pandas.DataFrame'). The `SchemaProcessor` uses this to validate the data with `TypeValidator` before attempting to process it, ensuring a fail-fast mechanism.")

    # --- Strategy Selection ---
    processor_name: str = Field("DefaultSchemaProcessor",
        description="The registered name of the `ISchemaProcessor` strategy to use for this schema. This allows for custom, swappable processing logic for specialized cases.")

    # --- Data Mapping and Structuring ---
    is_list: Optional[bool] = Field(False,
        description="Specifies if the input data is a list that should be validated as a collection of `schema_name` instances. If True, the processor will use `pydantic.TypeAdapter(List[SchemaClass])` for validation. If False, it will use `SchemaClass.model_validate()`.")
      
    data_mapping: Dict[str, str] | Literal["__root__"] = Field(...,
        description="Defines how to map the input data into the target schema. This is a critical field for structuring the domain model.\n\
            - `__root__`: The entire data payload is passed directly to the model for validation. This is used when the data structure already matches the target model, or for Pydantic models that use a custom `__root__` field.\n\
            - `Dict[str, str]`: A dictionary mapping `{source_key: target_key}`. This allows for renaming fields from the data source to match the domain model's field names (e.g., `{\"user_id\": \"id\", \"user_name\": \"name\"}`).")

    # --- Static Data Injection ---
    static_fields: Dict[str, Any] = Field(default_factory=dict,
        description="A dictionary of static key-value pairs to be injected into the final domain model. These values are merged into the data *before* validation, allowing you to add constant or pre-determined data to every model instance.")



# ---------------------------------------------------------------------------
# View Configuration (Blueprint for ViewAssembler)
# ---------------------------------------------------------------------------



class ViewConfig(BaseModel):
    """
    The V3 Response System blueprint for assembling the final `DisplaySection` view model from one or more validated domain models.

    This configuration is the sole responsibility of the `ViewAssembler` strategy. It defines the final view's type (`view_type`) and explicitly maps the outputs of the named `data_providers` to the fields of the target `DisplaySection` model.
    
    """
    view_type: str = Field(...,
        description="The string discriminator used by the `AnyDisplaySection` tagged union to select the correct final `DisplaySection` model for validation (e.g., \"project_health_widget\").")
    
    field_mapping: Dict[str, str] = Field(...,
        description="The critical link between the data providers and the final view. This dictionary maps the logical names of the providers (from `SectionConfig.data_providers`) to the field names in the target `DisplaySection` model. Example: `{\"user_profile_provider\": \"summary\"}`.")
    
    assembler_name: str = Field("DefaultViewAssembler",
        description="The registered name of the `IViewAssembler` strategy to use for this section. This allows for custom, swappable assembly logic.")

    metadata: Dict[str, Any] = Field(default_factory=dict,
        description="A dictionary for any other presentation-specific data that does not belong in a domain model, such as UI hints, titles, descriptions, or layout weights.")




# ---------------------------------------------------------------------------
# Data Provider Configuration (Atomic unit of data transformation)
# ---------------------------------------------------------------------------

class DataProviderConfig(BaseModel):
    """
    Represents a single, self-contained, and atomic "unit of work" in the V3 Response System engine.

    Each `DataProviderConfig` defines a complete pipeline, from a single data source to a single, validated domain model (or a list of them).
    A final UI section is constructed by composing the outputs of one or more of these providers.
    """
    data_source: DataSourceConfig = Field(..., description="The configuration for where to find the initial raw data.")

    resolver: ResolverConfig = Field(..., description="The configuration for the resolver strategy that will fetch the data.")

    transformer_pipeline: List[TransformerConfig] = Field(default_factory=list, description="An ordered list of transformation steps to process the raw data.")
    
    schema_config: SchemaConfig = Field(..., description="The V3 Response System schema configuration that defines how to turn the transformed data into a validated domain model.")



# ---------------------------------------------------------------------------
# Section Configuration (Top-level composite section builder)
# ---------------------------------------------------------------------------


class FallbackDataConfig(BaseModel):
    """
    Configuration for generating a fallback UI section when a build fails.
    """
    message: Optional[str] = Field(
        "This section could not be loaded due to an internal error.",
        description="A safe, user-friendly message to display in the fallback UI."
    )


class SectionConfig(BaseModel):
    """
    The top-level V3 Response System configuration for a single, potentially composite, UI section.

    This model serves as the master blueprint for the `SectionBuildStrategy`. It defines the final view to be built (`view`)
    and orchestrates the execution of all the necessary data pipelines (`data_providers`) required to populate that view.
    """
    section_name: str = Field(..., description="A unique, logical name for this section configuration.")

    view: "ViewConfig" = Field(..., description="The V3 Response System view configuration that defines the final assembly of the `DisplaySection`.")

    data_providers: Dict[str, DataProviderConfig] = Field(..., description="A dictionary of named data providers. The keys are logical names for the data pipelines (e.g., \"user_profile_provider\") and must correspond to the keys in `view.field_mapping`.")
    
    build_strategy_name: str = Field("DefaultSectionBuildStrategy", 
        description="The registered name of the `ISectionBuildStrategy` to use for this section. This allows for custom, swappable orchestration logic.")

    fallback_config: Optional[FallbackDataConfig] = Field(
        None,
        description="If provided, enables a fallback UI section to be generated on build failure."
    )



# ---------------------------------------------------------------------------
# Response Profile Base + Final Model
# ---------------------------------------------------------------------------

class BaseResponseProfile(BaseModel):
    """
    Defines the abstract base for all V3 response profiles.

    It establishes the core, immutable metadata common to every profile, such as its unique
    name and schema version. By using `frozen=True`, it ensures that loaded profile
    configurations are treated as immutable, read-only objects, preventing unintended
    runtime modifications and ensuring predictable behavior.
    """
    model_config = ConfigDict(
        str_strip_whitespace=True,
        frozen=True,
    )

    profile_name: str = Field(..., description="Unique name of the response profile.")
    version: Literal["3.0"] = Field("3.0", description="Version identifier for this profile schema, fixed to '3.0'.")
    default_next_action: Optional[str] = Field(None, description="Default client-side next action to be suggested after the response is rendered.")
    failure_policy: Literal['strict', 'skip_on_failure'] = Field(
        'strict',
        description="Defines the behavior when a section build fails. 'strict' fails the entire response, 'skip_on_failure' continues and omits the failed section."
    )



class ResponseProfile(BaseResponseProfile):
    """
    
    Example Usage
    -------------
    Below is an example of how to define a complete Response Profile configuration for a two-section response:

    ```python
    from analytica.response.v3_models import (
        DataSourceConfig, ResolverConfig, TransformerConfig,
        SchemaConfig, ViewConfig, DataProviderConfig, SectionConfig,
        BaseResponseProfile, ResponseProfile
    )

    # --- Provider 1: User Summary ---
    user_profile_provider = DataProviderConfig(
        data_source=DataSourceConfig(source="response", path="self.user.data"),
        resolver=ResolverConfig(resolver_name="basic_resolver", resolver_mode="sync"),
        transformer_pipeline=[
            TransformerConfig(transformer_name="normalize_user", consumes="dict", produces="dict.records"),
        ],
        schema=SchemaConfig(
            schema_name="UserSummarySchema",
            expects="dict.records",
            data_mapping={"user_id": "id", "user_name": "name"},
            static_fields={"status": "active"}
        )
    )

    # --- Provider 2: Project Health ---
    project_health_provider = DataProviderConfig(
        data_source=DataSourceConfig(source="response", path="self.project.metrics"),
        resolver=ResolverConfig(resolver_name="metrics_resolver"),
        transformer_pipeline=[],
        schema=SchemaConfig(
            schema_name="ProjectHealthSchema",
            expects="dict.records",
            data_mapping="__root__"
        )
    )

    # --- Section Configurations ---
    user_section = SectionConfig(
        section_name="user_summary",
        view=ViewConfig(
            view_type="user_summary_view",
            field_mapping={"user_profile_provider": "summary"},
            metadata={"title": "User Summary"}
        ),
        data_providers={"user_profile_provider": user_profile_provider}
    )

    project_section = SectionConfig(
        section_name="project_health",
        view=ViewConfig(
            view_type="project_health_view",
            field_mapping={"project_health_provider": "table"},
            metadata={"title": "Project Health"}
        ),
        data_providers={"project_health_provider": project_health_provider}
    )

    # --- Response Profile ---
    profile = ResponseProfile(
        profile_name="ProjectDashboardProfile",
        version="3.0",
        default_next_action=None,
        client_sections_order=["user_summary", "project_health"],
        section_configs={
            "user_summary": user_section,
            "project_health": project_section,
        }
    )
    ```

    This configuration fully defines how raw response data should be resolved, transformed, validated,
    and assembled into a multi-section client response in the V3 engine.
    """

    client_sections_order: List[str] = Field(..., description="Ordered list of section keys for rendering.")
    section_configs: Dict[str, SectionConfig] = Field(..., description="Mapping of section names to their configs.")

    # --- V3.1 Dynamic Validator Field ---
    display_section_union: Any = Field(
        DefaultAnyDisplaySection,
        exclude=True,
        description="The Pydantic Union model to use for validating the final display sections. This allows for profile-specific section types."
    )

    @field_validator('section_configs')
    @classmethod
    def validate_keys_match_order(cls, v: Dict[str, SectionConfig], info: Any) -> Dict[str, SectionConfig]:
        order = info.data.get('client_sections_order', [])
        missing = set(order) - set(v.keys())
        if missing:
            raise ValueError(f"Sections {missing} listed in order but missing in section_configs")
        return v


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

__all__ = [
    "DataSourceConfig",
    "ResolverConfig",
    "TransformerConfig",
    "SchemaConfig",
    "ViewConfig",
    "DataProviderConfig",
    "SectionConfig",
    "BaseResponseProfile",
    "ResponseProfile",
]
