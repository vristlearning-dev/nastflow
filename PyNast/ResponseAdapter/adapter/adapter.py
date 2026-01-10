"""
ResponseAdapter module (refactored)
==================================

High-level adapter that transforms internal service responses into
client-facing ClientResponse objects using small, testable components.

Overview
--------
This module composes explicit, single-responsibility components:
- ProfileFetcher: retrieves and validates ResponseProfile definitions.
- DisplaySectionAssembler: builds profile-defined display sections via a
    builder-factory protocol (creates one builder instance per section).
- MetadataEnricher: merges request metadata with profile defaults and
    validates a ResponseMetadata model.
- ErrorTranslator: maps internal error payloads to client-facing ClientError
    variants (discriminator-based) with a failsafe generic fallback.
- ResponseAdapter: orchestrates the pipeline (fetch profile, assemble
    sections, enrich metadata, translate errors) and returns a validated
    ClientSuccessResponse or ClientErrorResponse.

Public API
----------
Classes intended for injection and direct use:
- ProfileFetcher(response_profile_registry)
        - fetch_profile(adapter_input: IAdapterInput) -> ResponseProfile
- DisplaySectionAssembler(builder_factory)
        - assemble_sections(response_profile: ResponseProfile, adapter_input: IAdapterInput)
            -> List[AnyDisplaySection]
- MetadataEnricher()
        - enrich(initial_metadata: Dict[str, Any], response_profile: ResponseProfile)
            -> ResponseMetadata
- ErrorTranslator()
        - translate(error_data: Dict[str, Any], correlation_id: str, default_message: str)
            -> ClientError
- ResponseAdapter(profile_fetcher, section_assembler, metadata_enricher, error_translator)
        - transform(adapter_input: IAdapterInput) -> ClientResponse

Collaborators / Expectations
---------------------------
- IAdapterInput: proxy exposing metadata (incl. correlation_id), is_error(),
    get_error_data(), message, section_context, and any payload resolvers.
- ResponseProfile, SectionConfig, ResponseMetadata, ClientError, ClientResponse:
    Pydantic models used for validation and typed envelopes.
- Builder factory: a protocol that creates fresh ISectionBuilder instances
    per section (fluent API: with_config(...).build(...)).

Error Handling
--------------
- Known domain errors (ProfileNotFoundError, ProfileConfigError,
    SectionBuilderError, TransformationError) are raised as defined by the
    domain exc module and include correlation_id where possible.
- ErrorTranslator builds client-safe errors and redacts/omits sensitive internals.
- The ResponseAdapter acts as a "safety net": it standardizes Pydantic and
    unexpected failures into TransformationError when necessary.

Observability & Tracing
-----------------------
- Logging uses correlation_id from metadata in warnings/errors/critical logs.
- Key events: profile fetch, profile validation, section build failures,
    metadata validation failures, final assembly errors.

Extensibility
-------------
- Swap ErrorTranslator to support new internal error mappings/redaction rules.
- Provide different builder factories to change how display sections are built.
- Replace Registry backing ProfileFetcher to add caching or remote storage.

Thread Safety
-------------
- Thread-safe when injected dependencies (registry, builder factory) are thread-safe.
- Builders must be created per-request; assembler uses a factory to ensure this.

Testing Guidance
----------------
- Unit-test components independently by injecting mocks/stubs for registry,
    builder factory, and adapter input.
- Integration tests should assert correct success and error envelopes for
    representative profiles and internal error payloads.
"""

# ResponseAdapter v6.1 (With Dynamic Error Translation)

from __future__ import annotations
import logging, rich
from typing import Any, Dict, List, Optional, TYPE_CHECKING, Generic, Protocol

from pydantic import ValidationError as PydanticValidationError, TypeAdapter

from PyNast.ResponseAdapter.profiles import ResponseProfile
from ..exc import exc, exc_enum as enums
from PyNast.ResponseAdapter.models import (
    AnyDisplaySection,
    ClientResponse,
    ResponseMetadata,
    GenericClientError,
    ClientSuccessResponse,
    ClientErrorResponse,
    ErrorDetails,
    InternalErrorResponse,
)
from PyNast.ResponseAdapter.models.response.client import ClientError
from .protocols import ISectionBuilderFactory, SectionBuilder
from PyNast.ResponseAdapter.interfaces import IResponseAdapter
from .interfaces import IAdapterInput
from .context import ResponseAdapterContext

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from .interfaces import IAdapterInput
    from PyNast.actions.V2.results import HandlerResult
    from PyNast.ResponseAdapter.builders.factories.section_builder_factory import (
        SectionBuilderFactory,
    )

# ====================== Protocols for Type Hinting ======================


class ProfileRegistryProtocol(Protocol):
    """Defines the expected interface for a response profile registry."""

    def get(self, key: str) -> Optional[Dict[str, Any]]: ...


type IProfileRegistry = ProfileRegistryProtocol

# ====================== Core Components ======================


class ErrorTranslator:
    """
    Translates internal error data into a structured, client-facing ClientError model.

    Role:
        This component's single responsibility is to map an internal, dictionary-based
        error representation into a validated Pydantic `ClientError` tagged union. It uses
        a simple dictionary lookup to select the correct client-facing error type,
        decoupling the rest of the system from the specifics of error formatting.

    Signature:
        ```
        def __init__(self):
            ...
        ```

    Usage
    -----------------------------------
    Run these lines in a Python REPL (or an interactive script) to exercise the translator
    with real data:

    >>> from PyNast.ResponseAdapter.adapter.adapter import ErrorTranslator
    >>> translator = ErrorTranslator()
    >>> internal_error = {
    ...     "error_type": "DataOperationError",
    ...     "message": "Failed to update user record.",
    ...     "code": "DB_UPDATE_FAILED",
    ...     "severity": "ERROR",
    ...     "details": {"operation": "update", "table": "users", "user_id": 123}
    ... }
    >>> client_error = translator.translate(
    ...     error_data=internal_error,
    ...     correlation_id="corr-abc-123",
    ...     default_message="A database error occurred."
    ... )
    >>> # Inspect the resulting Pydantic model
    >>> print(client_error.error_kind)
    data_operation
    >>> print(client_error.correlation_id)
    corr-abc-123
    >>> # Access specialized fields if present (example: operation/table)
    >>> getattr(client_error, "operation", None)
    'update'
    >>> getattr(client_error, "table", None)
    'users'

    Notes:
        - The `_type_to_kind_map` controls mapping from internal `error_type` to the
          client-facing `error_kind` discriminator. Extend it to support new types.
        - If the specialized model fails validation, the translator logs a warning and
          returns a `GenericClientError` with safe defaults to guarantee a valid response.
    """

    def __init__(self):
        # This map is the key to dynamic selection.
        # It maps the internal `error_type` (a class name)
        # to the client-facing `error_kind` (the Pydantic discriminator).
        self._type_to_kind_map = {
            "DataOperationError": "data_operation",
            "ValidationError": "generic",  # Example
            # Add new mappings here without changing other code
        }

    def translate(
        self, error_data: Dict[str, Any], correlation_id: str, default_message: str
    ) -> ClientError:
        """
        Dynamically builds the correct ClientError model based on the
        error_data's 'error_type'.
        """

        # 1. Get the internal error type (e.g., "DataOperationError")
        internal_type = error_data.get("error_type", "GenericError")

        # 2. Find the client-facing discriminator (e.g., "data_operation")
        # This REPLACES the if-else block.
        error_kind = self._type_to_kind_map.get(internal_type, "generic")

        # 3. Get the specialized data from 'details'
        details = error_data.get("details", {}) or {}

        # 4. Prepare the *full* data dictionary for Pydantic
        # This is exactly what you suggested: generic args + keywords dict
        client_error_data = {
            "error_kind": error_kind,  # The crucial discriminator
            "correlation_id": correlation_id,
            "message": error_data.get("message", default_message),
            "code": error_data.get("code", "UNKNOWN_ERROR"),
            "severity": error_data.get("severity", "ERROR").upper(),
            # Pass all specialized fields (e.g., 'operation', 'column_name')
            **details,
        }

        # 5. Let Pydantic's TaggedUnion do the dynamic selection
        try:
            # Pydantic sees "error_kind": "data_operation" and
            # *automatically* uses the DataOperationError model.
            return TypeAdapter(ClientError).validate_python(client_error_data)
        except PydanticValidationError as e:
            # Fallback if the data is bad
            logger.warning(
                f"Failed to build specialized ClientError for kind '{error_kind}': {e}. Falling back to generic."
            )
            # Ensure failsafe data doesn't have the bad fields
            failsafe_data = {
                "error_kind": "generic",
                "correlation_id": correlation_id,
                "message": default_message,
                "code": "ERR_TRANSLATION_FAILURE",
                "severity": "CRITICAL",
            }
            return GenericClientError(**failsafe_data)


class ProfileFetcher:
    """
    Retrieves and validates a `ResponseProfile` from a registry.

    Role:
        This component is the first step in the `ResponseAdapter` pipeline. Its sole
        responsibility is to fetch the raw configuration for a response profile based
        on a name provided in the input metadata, then validate that configuration
        against the `ResponseProfile` Pydantic model. It provides robust error
        handling for common failure modes like missing profiles or malformed data.

    Signature
        ```
        def __init__(self, response_profile_registry: IProfileRegistry):
            ...
        ```

    Example
        Run these lines in a Python REPL (python -i or an interactive notebook) to
        exercise ProfileFetcher against a simple in-memory registry:


        >>> from types import SimpleNamespace
        >>> from PyNast.ResponseAdapter.adapter.adapter import ProfileFetcher
        >>> # Minimal dict-like registry: must implement .get(key)
        >>> registry = {
        ...     "TestProfile": {
        ...         "profile_name": "TestProfile",
        ...         "version": "1.0",
        ...         "failure_policy": "strict",
        ...         "client_sections_order": ["welcome_message"],
        ...         "section_configs": {
        ...             "welcome_message": {"type": "text", "content": "Hello, world!"}
        ...         },
        ...         "default_next_action": "continue"
        ...     }
        ... }
        >>> # Create the fetcher with the in-memory registry
        >>> fetcher = ProfileFetcher(registry)
        >>> # Provide a minimal adapter input object that exposes .metadata
        >>> adapter_input = SimpleNamespace(metadata={"response_profile": "TestProfile", "correlation_id": "corr-1"})
        >>> # Fetch and validate the profile
        >>> profile = fetcher.fetch_profile(adapter_input)
        >>> print(profile.profile_name)
        TestProfile

    Notes:
        - The example uses types.SimpleNamespace as a minimal stand-in for IAdapterInput;
          in real code provide a full IAdapterInput implementation.
        - The registry must be dict-like and implement .get(key). Replace the in-memory
          dict with your real registry implementation (DB, file, remote service) as needed.
    """

    def __init__(self, response_profile_registry: IProfileRegistry):
        """
        Initializes the fetcher with a registry dependency.

        Args:
            response_profile_registry (IProfileRegistry): The registry from which to retrieve
                                             the ResponseProfile. This is expected
                                             to have a `.get(key)` method that
                                             raises a `KeyError` if not found.
        """
        if not hasattr(response_profile_registry, "get"):
            raise TypeError(
                "response_profile_registry must be a dict-like object with a .get() method."
            )
        self._response_profile_registry = response_profile_registry

    def fetch_profile(self, adapter_input: IAdapterInput) -> ResponseProfile:
        """
        Fetches, validates, and returns the response profile specified in
        the adapter_input's metadata.

        Args:
            adapter_input (IAdapterInput): The proxy object containing all
                                           response data.

        Returns:
            ResponseProfile: A validated ResponseProfile Pydantic model.

        Raises:
            ProfileNotFoundError: If the 'response_profile' key is missing
                                          from the metadata, or if the key does
                                          not exist in the registry (4xx style).
            ProfileConfigError: If the profile is found but its data is
                                        malformed and fails Pydantic validation
                                        (5xx style).
            RegistryError: For other unexpected errors during registry
                                   access.
        """
        correlation_id = adapter_input.metadata.get("correlation_id")

        # 1. Check for the profile_name in the metadata
        profile_name = adapter_input.metadata.get("response_profile")
        if not profile_name:
            logger.warning(
                f"Response profile name is missing from metadata. CorrelationID: {correlation_id}"
            )
            raise exc.ProfileNotFoundError(
                "Response profile name is missing from metadata.",
                code=enums.ProfileRegistryCode.PROFILE_NOT_FOUND,
                profile_name="<MISSING>",
                correlation_id=correlation_id,
            )

        try:
            raw_profile_data = self._response_profile_registry.get(profile_name)
            if raw_profile_data is None:
                raise KeyError(f"Registry returned None for key: {profile_name}")

        except KeyError as e:

            msg = f"Profile '{profile_name}' not found in registry. CorrelationID: {correlation_id}"
            logger.warning(msg)
            raise exc.ProfileNotFoundError(
                msg,
                code=enums.ProfileRegistryCode.PROFILE_NOT_FOUND,
                profile_name=profile_name,
                correlation_id=correlation_id,
            ) from e

        except Exception as e:
            logger.error(
                f"An unexpected error occurred retrieving profile '{profile_name}' from registry. Error: {e}. CorrelationID: {correlation_id}",
                exc_info=True,
            )
            raise exc.RegistryError.create(
                code=enums.RegistryCode.ITEM_NOT_FOUND,
                message=f"An unexpected error occurred while retrieving from registry: {e}",
                details={
                    "item_name": profile_name,
                    "registry_name": self._response_profile_registry.__class__.__name__,
                },
                original_exception=e,
                correlation_id=correlation_id,
            ) from e

        try:
            validated_profile = ResponseProfile.model_validate(raw_profile_data)
            logger.debug(f"Successfully fetched and validated profile: {profile_name}")
            return validated_profile
        except PydanticValidationError as e:
            logger.critical(
                f"CRITICAL: Profile '{profile_name}' is malformed and failed Pydantic validation. This is a server configuration error. Errors: {e.errors()}. CorrelationID: {correlation_id}",
                exc_info=True,
            )
            raise exc.ProfileConfigError.create(
                code=enums.ProfileConfigCode.PROFILE_VALIDATION_FAILED,
                profile_name=profile_name,
                validation_errors=e.errors(),
                correlation_id=correlation_id,
            ) from e
        except Exception as e:
            logger.error(
                f"An unexpected error occurred during profile validation for '{profile_name}'. Error: {e}. CorrelationID: {correlation_id}",
                exc_info=True,
            )
            raise exc.ProfileConfigError.create(
                code=enums.ProfileConfigCode.PROFILE_VALIDATION_FAILED,
                message=f"An unexpected error occurred during profile validation: {e}",
                profile_name=profile_name,
                original_exception=e,
                correlation_id=correlation_id,
            ) from e


class DisplaySectionAssembler(Generic[SectionBuilder]):
    """
    Orchestrates the creation of all UI display sections for a response.

    Role:
        This component iterates through the sections defined in a `ResponseProfile`
        and uses a `SectionBuilderFactory` to create and execute a builder for each
        one. It is responsible for the core "build" loop of the adapter. It also
        implements the resilience logic (strict vs. skip_on_failure) for handling
        individual section build failures.

    Signature
        ```
        def __init__(self, builder_factory: SectionBuilderFactory[SectionBuilder]):
            ...
        ```

    REPL real-use example (no mocks)
        Run these lines in a Python REPL to exercise the assembler with small,
        concrete helper classes (this demonstrates real usage without test doubles):

        >>> # Minimal helper implementations usable in a quick REPL
        >>> from types import SimpleNamespace
        >>>
        >>> class SimpleSection:
        ...     def __init__(self, name, content):
        ...         self.name = name
        ...         self.content = content
        ...     def __repr__(self):
        ...         return f"SimpleSection(name={self.name!r}, content={self.content!r})"
        >>>
        >>> class SimpleSectionContext:
        ...     def set_config(self, cfg):
        ...         # store the active section config (builder can read from context if needed)
        ...         self.current_config = cfg
        >>>
        >>> class SimpleBuilder:
        ...     def __init__(self, context):
        ...         self._context = context
        ...         self._cfg = None
        ...     def with_config(self, cfg):
        ...         self._cfg = cfg
        ...         return self
        ...     def build(self, validator_union=None):
        ...         # Build a simple display section from the provided config.
        ...         name = self._cfg.get("name") or "unnamed"
        ...         content = self._cfg.get("content") or ""
        ...         return SimpleSection(name=name, content=content)
        >>>
        >>> class SimpleFactory:
        ...     def create(self, context):
        ...         # Return a fresh builder instance per request
        ...         return SimpleBuilder(context)
        >>>
        >>> # Instantiate the assembler with the simple factory
        >>> assembler = DisplaySectionAssembler(builder_factory=SimpleFactory())
        >>>
        >>> # Prepare a minimal, duck-typed ResponseProfile and adapter input
        >>> profile = SimpleNamespace(
        ...     client_sections_order=["welcome", "summary"],
        ...     section_configs={
        ...         "welcome": {"name": "welcome", "content": "Hello, user!"},
        ...         "summary": {"name": "summary", "content": "Summary content"}
        ...     },
        ...     failure_policy="strict",
        ...     profile_name="DemoProfile",
        ...     display_section_union=None  # not used by SimpleBuilder
        ... )
        >>>
        >>> adapter_input = SimpleNamespace(
        ...     metadata={"correlation_id": "corr-01"},
        ...     section_context=SimpleSectionContext()
        ... )
        >>>
        >>> # Assemble sections (real objects produced, no mocking)
        >>> sections = assembler.assemble_sections(profile, adapter_input)
        >>> print(sections)
        [SimpleSection(name='welcome', content='Hello, user!'),
         SimpleSection(name='summary', content='Summary content')]

    Notes:
        - This example uses very small, explicit helper classes so you can copy/paste
          into a REPL and experiment. Replace SimpleBuilder/SimpleFactory with your
          real implementations when integrating.
        - Because the assembler depends only on a factory protocol, it's easy to
          swap in different builders for different UI section types.
    """

    def __init__(self, builder_factory: SectionBuilderFactory[SectionBuilder]):
        """
        Initializes the assembler with a factory for creating `ISectionBuilder` instances.
        """
        self._builder_factory: SectionBuilderFactory[SectionBuilder] = builder_factory

    def assemble_sections(
        self, response_profile: ResponseProfile, adapter_input: IAdapterInput
    ) -> List[AnyDisplaySection]:
        """
        Builds all display sections defined in the response profile.
        This method now supports configurable failure policies.
        """
        sections: List[AnyDisplaySection] = []
        section_context = adapter_input.section_context
        correlation_id = adapter_input.metadata.get("correlation_id")

        for section_name in response_profile.client_sections_order:
            section_config = response_profile.section_configs.get(section_name)
            try:
                if not section_config:
                    raise exc.ProfileConfigError.create(
                        code=enums.ProfileConfigCode.SECTION_CONFIG_INVALID,
                        message=f"Configuration for section '{section_name}' not found in profile '{response_profile.profile_name}'.",
                        details={
                            "section_name": section_name,
                            "profile_name": response_profile.profile_name,
                        },
                    )

                # Update the context with the config for the current section.
                section_context.set_config(section_config)

                # The builder factory receives the scoped context.
                builder_instance = self._builder_factory.create(section_context)

                # Pass the dynamic validator union from the profile to the build method.
                section = builder_instance.with_config(section_config).build(
                    validator_union=response_profile.display_section_union
                )
                sections.append(section)

            except Exception as e:
                logger.error(
                    f"Failed to build section '{section_name}'. Failure Policy: '{response_profile.failure_policy}'. Error: {e}",
                    exc_info=True,
                    extra={"correlation_id": correlation_id},
                )

                if response_profile.failure_policy == "strict":
                    if isinstance(e, exc.ResponseAdapterError):
                        raise
                    else:
                        error_type = type(e).__name__
                        error_msg = str(e)
                        new_message = (
                            f"An unexpected failure occurred in section '{section_name}'. "
                            f":: Root Cause: {error_type} - {error_msg}"
                        )
                        raise exc.SectionBuilderError.create(
                            code=enums.SectionBuilderCode.GENERIC_BUILD_FAILURE,
                            message=new_message,
                            section_name=section_name,
                            original_exception=e,
                            correlation_id=correlation_id,
                        ) from e

                elif response_profile.failure_policy == "skip_on_failure":
                    if section_config and section_config.fallback_config:
                        logger.info(
                            f"Generating fallback ErrorSection for failed section '{section_name}'."
                        )

                        # FIXME: This ErrorSection is not available and not created, this should be
                        # DisplaySection that is responsible to Pass all Error to Client
                        fallback_section = ErrorSection(
                            failed_section_name=section_name,
                            error_message=section_config.fallback_config.message,
                            correlation_id=correlation_id,
                        )
                        sections.append(fallback_section)
                    else:
                        logger.warning(
                            f"Skipping failed section '{section_name}' as per policy (no fallback configured)."
                        )
                    continue

        return sections


class MetadataEnricher:
    """
    Populates and validates the final `ResponseMetadata` for a client response.

    Role:
        This component is responsible for taking the initial metadata from the
        input, enriching it with data from the `ResponseProfile` (like the profile
        name and default next action), and validating the final result against the
        `ResponseMetadata` Pydantic model. It acts as a "safety net" for all
        metadata-related operations.

    Signature:
        ```
        def __init__(self):
            ...
        ```

    REPL real-use example (no mocks)
        Run these lines in a Python REPL to exercise MetadataEnricher with small,
        concrete helper objects (real usage without test doubles):

        >>> from types import SimpleNamespace
        >>> from PyNast.ResponseAdapter.adapter.adapter import MetadataEnricher
        >>>
        >>> # Minimal adapter input that resembles the IAdapterInput contract
        >>> adapter_input = SimpleNamespace()
        >>> adapter_input.metadata = {"action_name": "process_data", "correlation_id": "corr-123"}
        >>> adapter_input.is_error = lambda: False
        >>> adapter_input.get_error_data = lambda: {}
        >>> adapter_input.message = "OK"
        >>> adapter_input.section_context = SimpleNamespace(set_config=lambda cfg: None)
        >>>
        >>> # Minimal profile-like object
        >>> profile = SimpleNamespace()
        >>> profile.profile_name = "DataProcessingProfile"
        >>> profile.default_next_action = "view_results"
        >>>
        >>> enricher = MetadataEnricher()
        >>> metadata = enricher.enrich(adapter_input, adapter_input.metadata, profile)
        >>>
        >>> # Inspect the resulting Pydantic model
        >>> print(type(metadata).__name__)               # ResponseMetadata
        >>> print(metadata.profile_name)                 # DataProcessingProfile
        >>> print(metadata.next_action)                  # view_results
        >>> print(metadata.action_name)                  # process_data

    Notes:
        - Uses only tiny, explicit helper objects so you can copy/paste into a REPL.
        - Replace SimpleNamespace objects with your real IAdapterInput / ResponseProfile
          instances when integrating.
    """

    def enrich(
        self,
        adapter_input: IAdapterInput,
        initial_metadata: Dict[str, Any],
        response_profile: ResponseProfile,
    ) -> ResponseMetadata:
        """
        Enriches and validates the initial metadata against the ResponseMetadata model.

        Args:
            initial_metadata (Dict[str, Any]): The base metadata from the
                                               adapter input.
            response_profile (ResponseProfile): The profile containing defaults
                                                (e.g., profile_name).

        Returns:
            ResponseMetadata: A validated Pydantic model.

        Raises:
            TypeValidationFailure: If validation of the final metadata object fails.
            ResponseAdapterError: For any other unexpected failures.
        """
        enriched_data = initial_metadata.copy()

        # Here we will use the metadata enrichment business logic.
        correlation_id = initial_metadata.get("correlation_id", "unknown")

        try:
            # Add profile-specific metadata
            enriched_data["correlation_id"] = correlation_id
            enriched_data["action_name"] = initial_metadata.get(
                "action_name", "unknown"
            )
            enriched_data["profile_name"] = response_profile.profile_name
            if response_profile.default_next_action:
                enriched_data["next_action"] = response_profile.default_next_action

            # Use Pydantic to validate and create the metadata object
            return ResponseMetadata(**enriched_data)

        except PydanticValidationError as e:
            # --- V3 SAFETY NET (HANDLES UNKNOWN FAILURE) ---
            logger.critical(
                f"CRITICAL: Failed to validate ResponseMetadata for profile '{response_profile.profile_name}'. This is a data integrity error. CorrelationID: {correlation_id}",
                exc_info=True,
            )
            error_msg = str(e.errors())
            new_message = (
                f"Failed to validate ResponseMetadata for profile '{response_profile.profile_name}'. "
                f":: Root Cause: PydanticValidationError - {error_msg}"
            )
            raise exc.TypeValidationFailure.create(
                code=enums.ValidationCode.METADATA_VALIDATION_FAILED,
                message=new_message,
                details={
                    "profile_name": response_profile.profile_name,
                    "validation_errors": e.errors(),
                },
                correlation_id=correlation_id,
            ) from e

        except Exception as e:
            # --- V3 SAFETY NET (HANDLES UNKNOWN FAILURE) ---
            logger.error(
                f"An unexpected error occurred during metadata enrichment for profile '{response_profile.profile_name}'. CorrelationID: {correlation_id}",
                exc_info=True,
            )
            error_type = type(e).__name__
            error_msg = str(e)
            new_message = (
                f"An unexpected failure occurred during metadata enrichment for '{response_profile.profile_name}'. "
                f":: Root Cause: {error_type} - {error_msg}"
            )
            raise exc.ResponseAdapterError(
                message=new_message,
                code="ERR_METADATA_ENRICHMENT_UNEXPECTED",
                component_name="MetadataEnricher",
                original_exception=e,
                correlation_id=correlation_id,
            ) from e


class ResponseAdapter(IResponseAdapter):
    """
    The central orchestrator for the client response transformation pipeline.

    Role:
        This class acts as the "Composition Root" for the transformation process.
        It does not contain any business logic itself. Instead, it orchestrates a
        series of injected, single-purpose components (`ProfileFetcher`,
        `DisplaySectionAssembler`, `MetadataEnricher`, `ErrorTranslator`) to build a
        final, validated `ClientResponse`. Its primary method, `transform`,
        also serves as the top-level "safety net" for the entire pipeline.

    Signature
        ```
        def __init__(self, profile_fetcher: ProfileFetcher,
                     section_assembler: DisplaySectionAssembler,
                     metadata_enricher: MetadataEnricher,
                     error_translator: ErrorTranslator):
            ...
        ```

    Examples:
        Copy/paste the following into a Python REPL (python -i or an interactive notebook).
        This demonstrates a fully runnable, minimal setup using the real classes defined
        alongside this adapter and tiny helper implementations for builders/registry.

        >>> from types import SimpleNamespace
        >>> # --- Minimal display section classes used by the builder ---
        >>> class SimpleSection:
        ...     def __init__(self, name, content):
        ...         self.name = name
        ...         self.content = content
        ...     def __repr__(self):
        ...         return f"SimpleSection(name={self.name!r}, content={self.content!r})"
        >>>
        >>> class SimpleSectionContext:
        ...     def set_config(self, cfg):
        ...         self.current_config = cfg
        >>>
        >>> # --- A tiny builder that matches the factory/with_config/build contract ---
        >>> class SimpleBuilder:
        ...     def __init__(self, context):
        ...         self._context = context
        ...         self._cfg = None
        ...     def with_config(self, cfg):
        ...         self._cfg = cfg
        ...         return self
        ...     def build(self, validator_union=None):
        ...         name = self._cfg.get("name") or "unnamed"
        ...         content = self._cfg.get("content") or ""
        ...         return SimpleSection(name=name, content=content)
        >>>
        >>> class SimpleFactory:
        ...     def create(self, context):
        ...         return SimpleBuilder(context)
        >>>
        >>> # --- Minimal in-memory registry (dict-like) used by ProfileFetcher ---
        >>> registry = {
        ...     "DemoProfile": {
        ...         "profile_name": "DemoProfile",
        ...         "version": "1.0",
        ...         "failure_policy": "strict",
        ...         "client_sections_order": ["welcome", "summary"],
        ...         "section_configs": {
        ...             "welcome": {"name": "welcome", "content": "Hello, user!"},
        ...             "summary": {"name": "summary", "content": "Summary content"}
        ...         },
        ...         "default_next_action": "continue"
        ...     }
        ... }
        >>>
        >>> # --- Instantiate real components (ProfileFetcher, DisplaySectionAssembler, etc.) ---
        >>> fetcher = ProfileFetcher(registry)
        >>> assembler = DisplaySectionAssembler(builder_factory=SimpleFactory())
        >>> enricher = MetadataEnricher()
        >>> translator = ErrorTranslator()
        >>>
        >>> # --- Create the adapter with concrete components ---
        >>> adapter = ResponseAdapter(profile_fetcher=fetcher,
        ...                           section_assembler=assembler,
        ...                           metadata_enricher=enricher,
        ...                           error_translator=translator)
        >>>
        >>> # --- Prepare a minimal, duck-typed adapter input for a success path ---
        >>> adapter_input = SimpleNamespace()
        >>> adapter_input.metadata = {"response_profile": "DemoProfile", "correlation_id": "corr-01"}
        >>> adapter_input.is_error = lambda: False
        >>> adapter_input.get_error_data = lambda: {}
        >>> adapter_input.message = "Operation completed successfully."
        >>> adapter_input.section_context = SimpleSectionContext()
        >>>
        >>> # --- Run the transformation and inspect the result ---
        >>> client_response = adapter.transform(adapter_input)
        >>> type(client_response).__name__
        'ClientSuccessResponse'
        >>> client_response.message
        'Operation completed successfully.'
        >>> client_response.display
        [SimpleSection(name='welcome', content='Hello, user!'),
         SimpleSection(name='summary', content='Summary content')]

    Notes:
        - This example uses the real ProfileFetcher, DisplaySectionAssembler,
          MetadataEnricher and ErrorTranslator classes implemented in this module.
        - Replace the SimpleFactory and SimpleBuilder with your application's
          concrete builders for full functionality.
    """

    def __init__(
        self,
        profile_fetcher: ProfileFetcher,
        section_assembler: DisplaySectionAssembler,
        metadata_enricher: MetadataEnricher,
        error_translator: ErrorTranslator,
    ):
        """
        Initializes the ResponseAdapter with its core component dependencies.

        This uses Dependency Inversion, allowing any component that matches
        the required interface to be plugged in.

        Args:
            profile_fetcher: A component responsible for fetching and validating
                             the `ResponseProfile` configuration.
            section_assembler: A component responsible for orchestrating the
                               build of all `DisplaySection` models.
            metadata_enricher: A component responsible for enriching and
                               validating the final `ResponseMetadata`.
            error_translator: A component responsible for translating internal
                              error data into client-facing `ClientError` models.
        """
        self._profile_fetcher = profile_fetcher
        self._section_assembler = section_assembler
        self._metadata_enricher = metadata_enricher
        self._error_translator = error_translator

    def _prepare_response(
        self,
        adapter_input: IAdapterInput,
        response_profile: ResponseProfile,
        sections: List[AnyDisplaySection],
    ) -> ClientResponse:
        """
        Private helper to assemble the final client response.

        This method encapsulates the final "direction" logic:
        1.  Calls the MetadataEnricher to get the final, validated metadata.
        2.  Inspects `adapter_input` to decide the (success/error) path.
        3.  Calls the ErrorTranslator if it's an error path.
        4.  Calls the Pydantic constructor (ClientSuccessResponse or
            ClientErrorResponse) to create and validate the final object.

        This method is designed to let all exceptions (e.g., from
        MetadataEnricher or Pydantic validation) bubble up to be
        handled by the "Safety Net" in `transform`.

        Args:
            adapter_input: The adapter input proxy.
            response_profile: The validated ResponseProfile.
            sections: The list of built AnyDisplaySection models.

        Returns:
            A fully constructed and validated ClientResponse object.
        """
        # --- Step 3a: Enrich Metadata ---
        # This call also performs validation and can raise ProfileConfigError.
        response_metadata = self._metadata_enricher.enrich(
            adapter_input, adapter_input.metadata, response_profile
        )
        action_name = response_metadata.action_name
        correlation_id = response_metadata.correlation_id

        # --- Step 3b: Direct Final Response (Success or Error) ---
        if adapter_input.is_error():
            # --- Error Path ---
            # Translate the internal error dict into a validated ClientError
            error_data = adapter_input.get_error_data()

            client_error = self._error_translator.translate(
                error_data=error_data,
                correlation_id=correlation_id,
                default_message="An error occurred.",
            )

            # Call Pydantic constructor to build and validate the final envelope
            return ClientErrorResponse(
                action_name=action_name, metadata=response_metadata, error=client_error
            )
        else:
            # --- Success Path ---
            success_message = adapter_input.message

            # Call Pydantic constructor to build and validate the final envelope
            return ClientSuccessResponse(
                action_name=action_name,
                message=success_message,
                metadata=response_metadata,
                display=sections,
            )

    def transform(self, adapter_input: IAdapterInput) -> ClientResponse:
        """
        Orchestrates the complete transformation of the internal response to a
        client-facing view using the IAdapterInput proxy.

        This method is the primary entry point and the V3-compliant "Safety Net"
        for the entire pipeline. It ensures all exceptions are standardized.

        Args:
            adapter_input (IAdapterInput): The proxy object.

        Returns:
            ClientResponse: A fully constructed, validated, and client-ready
                            response object.

        Raises:
            # --- V3 Exceptions ---
            ProfileNotFoundError: (From Step 1) If the response profile
                                 is not found in the registry.
            ProfileConfigError: (From Steps 1, 2, 3) If the profile config,
                                section config, or metadata fails Pydantic
                                validation (a 5xx server config error).
            SectionBuilderError: (From Step 2) If an individual display
                                 section fails to build.
            TransformationError: (From Safety Net) If the final assembly in
                                 `_prepare_response` fails with an unexpected
                                 Pydantic error or a generic Exception.
        """
        correlation_id = adapter_input.metadata.get("correlation_id", "unknown")
        response_profile: Optional[ResponseProfile] = None

        try:
            # Step 1: Fetch and validate the ResponseProfile configuration.
            response_profile = self._profile_fetcher.fetch_profile(adapter_input)

            # Step 2: Orchestrate the build of all display sections.
            sections = self._section_assembler.assemble_sections(
                response_profile, adapter_input
            )

            rich.print("Display Sections from Response Adapter Transform: ", sections)

            # Step 3: Delegate final assembly (enrich, translate, construct).
            return self._prepare_response(adapter_input, response_profile, sections)

        # --- V3 Safety Net: Known V3 Failures ---
        # This block catches any V3-standardized error (e.g.,
        # ProfileNotFoundError, SectionBuilderError) raised from Steps 1-3
        # and lets it pass through to the caller.
        except exc.ResponseAdapterError as e:
            logger.error(
                f"A known V3 error occurred during transformation: {e.message}"
            )
            raise

        # --- V3 Safety Net: Final Pydantic Validation Failure ---
        # This block catches a Pydantic error from the final
        # ClientSuccessResponse/ClientErrorResponse construction,
        # which is a critical, unhandled configuration error.
        except PydanticValidationError as e:
            logger.error(
                f"A PydanticValidationError occurred during final assembly. CorrelationID: {correlation_id}",
                exc_info=True,
            )
            error_msg = str(e.errors())
            new_message = (
                "A critical failure occurred while finalizing the client response. "
                f":: Root Cause: PydanticValidationError - {error_msg}"
            )
            raise exc.TypeValidationFailure.create(
                code=enums.ValidationCode.CLIENT_RESPONSE_VALIDATION_FAILURE,
                message=new_message,
                details={
                    "profile_name": (
                        response_profile.profile_name if response_profile else "unknown"
                    ),
                    "validation_errors": e.errors(),
                },
                original_exception=e,
                correlation_id=correlation_id,
            ) from e

        # --- V3 Safety Net: Unknown/Catastrophic Failure ---
        # This is the final fallback. It catches any non-V3, non-Pydantic
        # error (e.g., AttributeError, TypeError) from any component.
        except Exception as e:
            logger.error(
                f"An unexpected error occurred during response transformation: {e}",
                exc_info=True,
            )
            error_type = type(e).__name__
            error_msg = str(e)
            new_message = (
                "A critical failure occurred while finalizing the client response. "
                f":: Root Cause: {error_type} - {error_msg}"
            )
            raise exc.TransformationError.create(
                code=enums.TransformationCode.TRANSFORMATION_FAILURE,
                message=new_message,
                details={
                    "profile_name": (
                        response_profile.profile_name if response_profile else "unknown"
                    )
                },
                original_exception=e,
                correlation_id=correlation_id,
            ) from e

    # --- Start of IResponseAdapter Implementation ---

    def process(self, adapter_input: "IAdapterInput") -> Dict[str, Any]:
        """Processes a pre-structured input context into a client-facing dictionary."""
        client_response = self.transform(adapter_input)
        return client_response.model_dump(mode="json")

    def process_system_error(
        self, error: Exception, metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Transforms a raw system error into a generic error payload using the pipeline.

        This method constructs an InternalErrorResponse from the raw exception
        and then wraps it in the existing ResponseAdapterContext.
        """
        # 1. Construct ErrorDetails from the raw exception.
        #    Ensures sensitive details are not leaked.
        error_details = ErrorDetails(
            message="An unexpected system error occurred.",  # Generic message
            code="UNHANDLED_SYSTEM_ERROR",
            error_type=type(error).__name__,
            severity="CRITICAL",
            details={
                "original_message": str(error)
            },  # Include original message in details for logging
        )

        # 2. Construct InternalErrorResponse.
        internal_error_response = InternalErrorResponse(
            error=error_details, metadata=metadata
        )

        # 3. Wrap the InternalErrorResponse in the current ResponseAdapterContext.
        #    This allows the existing transform pipeline to process it.
        adapter_input = ResponseAdapterContext(internal_error_response)

        # 4. Execute the existing, robust transformation pipeline.
        client_response = self.transform(adapter_input)

        # 5. Convert the final Pydantic model to a dict for the dispatcher.
        return client_response.model_dump(mode="json")

    def process_background_ack(self, handler_result: "HandlerResult") -> Dict[str, Any]:
        """Bypasses the pipeline to return a simple acknowledgment.

        Args:
            handler_result ('HandlerResult'): The result object from a handler
                that successfully initiated a background task. Expected to
                contain details like a `task_id` and `action_name`.

        Returns:
            Dict[str, Any]: A simple dictionary acknowledging the request.
        """
        return {
            "status": "ack",
            "message": f"Task accepted for background processing.",
            "task_id": getattr(handler_result, "task_id", "unknown"),
            "action_name": getattr(handler_result, "action_name", "unknown"),
        }
