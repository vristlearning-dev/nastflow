"""
Response Pipeline Framework (Replaces MixResponseBuilder.py)

This module provides a robust, scalable, and decoupled architecture for
orchestrating the creation of a `MixResponse`. It implements the "V2 Plan"
by combining a Strategy Pattern with a Pipeline Executor, fully replacing
the original monolithic `MixResponseBuilder`.

This design adheres to SOLID principles by cleanly separating the
responsibilities of:
1.  **Configuration (The "What"):** `ResponseContext`
    A pure, stateless DTO holding all raw data for a response.
2.  **Configuration API (The "Configurator"):** `ResponseContextBuilder`
    A fluent API whose *only* job is to create a `ResponseContext` instance.
3.  **Logic (The "How"):** `IResponseBuildStrategy` (and its children)
    A set of Strategy-pattern interfaces and implementations that define *how*
    an internal or client response is actually constructed using the new
    Pydantic models and factories.
4.  **Execution (The "Executor"):** `ResponsePipeline`
    The orchestration engine that composes and executes the strategies.

Core Workflow:
1. A service uses `ResponseContextBuilder` to configure the desired response state
   (message, status, payload type, payload data, metadata, etc.).
2. The builder's `.build()` method validates the configuration and creates an
   immutable `ResponseContext` DTO.
3. An instance of `ResponsePipeline` (configured with specific `IResponseBuildStrategy`
   implementations) receives the `ResponseContext`.
4. The pipeline executes the `IInternalBuildStrategy` (e.g., `DefaultInternalBuildStrategy`)
   which uses the `InternalResponseFactory` to create a validated `InternalResponse`
   (Success or Error) from the context.
5. The pipeline executes the `IClientBuildStrategy` (e.g., `AdapterClientBuildStrategy`)
   which uses the `ResponseAdapter` to translate the `InternalResponse` into a
   validated `ClientResponseUnion` (Success or Error), leveraging the `ClientResponseFactory`.
6. The pipeline combines the results into a final `MixResponse` Pydantic model.
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Type, Union
from pydantic import ValidationError

# --- Import Core Refactored Pydantic Models ---
# These imports assume the files are structured according to our plan
# (e.g., in the same package or accessible via PYTHONPATH).
# Robust error handling for imports is included.

# Factories (from factory.py)
from .builders.response_factory import InternalResponseFactory, ClientResponseFactory

# Final Wrapper (from mix.py)
from .models.mixres import MixResponse, MixResponseValidationError

# Internal Models (from internal_response.py)
from .models.internal import (
    InternalResponse,
    InternalPayload,
    ErrorDetails,
    GenericPayload,
    AgentPayload,
    PipelinePayload,
    SessionPayload,
    ProjectPayload,
    InternalSuccessResponse,
    InternalErrorResponse
)

# Client Models (from client_response_refactored.py)

from .models.client import (
    ClientResponseUnion,
    ClientError,
    GenericClientError,
    DataOperationError,
    ResponseMetadata,
    ClientSuccessResponse,
    ClientErrorResponse
)

from PyNast.actions.models import Action
from PyNast.utils.context import CommandContext
from PyNast.ResponseAdapter.sections.sections import DisplaySection


# --- Placeholders & Interfaces ---
# Define interfaces and placeholders for external dependencies.

logger = logging.getLogger(__name__)


# --- ResponseAdapter Interface ---
class ResponseAdapter(ABC):
    """
    Abstract Base Class (Interface) for the Response Adapter.

    Responsible for translating internal data models into client-facing
    representations safely and appropriately. Concrete implementations must
    be provided and injected into the `AdapterClientBuildStrategy`.
    """
    @abstractmethod
    def translate_payload_to_display(
        self,
        payload: InternalPayload
    ) -> List[DisplaySection]:
        """Translates internal payload to client UI display sections."""
        raise NotImplementedError

    @abstractmethod
    def translate_error_to_client_error(
        self,
        error: ErrorDetails
    ) -> ClientError:
        """Translates internal error details to a safe client error model."""
        raise NotImplementedError

    @abstractmethod
    def translate_exception(
        self,
        exc: Exception,
        context: "ResponseContext"
    ) -> ClientError:
        """Translates unexpected exceptions into a failsafe client error model."""
        raise NotImplementedError


# --- Custom Pipeline Exceptions ---

class ResponsePipelineError(Exception):
    """Base exception for errors within the response pipeline framework."""
    pass

class ContextValidationError(ResponsePipelineError):
    """Raised by ResponseContextBuilder if configuration is invalid."""
    pass

class StrategyExecutionError(ResponsePipelineError):
    """Raised by IResponseBuildStrategy implementations during execution."""
    pass


# --------------------------------------------------------------------------
# Component 1: ResponseContext (The "What" / DTO)
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class ResponseContext:
    """
    Immutable Data Transfer Object (DTO) holding validated configuration and
    raw data needed to build a `MixResponse`. Created by `ResponseContextBuilder`.

    Attributes:
        message (str): Primary client-facing message.
        status_is_success (bool): Overall outcome flag.
        metadata (Dict[str, Any]): Shared metadata (action_name, correlation_id, etc.).
        payload_type (Optional[str]): Discriminator key for success payload model.
        payload_data (Dict[str, Any]): Raw data for the success payload model.
        internal_error_details (Dict[str, Any]): Raw data for the internal error model.
        command_context (Optional[CommandContext]): Optional originating context.
    """
    message: str
    status_is_success: bool
    metadata: Dict[str, Any] = field(default_factory=dict)
    payload_type: Optional[str] = None
    payload_data: Dict[str, Any] = field(default_factory=dict)
    internal_error_details: Dict[str, Any] = field(default_factory=dict)
    command_context: Optional[CommandContext] = None

    # __post_init__ from previous implementation is kept for basic sanity checks
    def __post_init__(self):
        """Basic sanity checks after immutable instance creation."""
        if self.status_is_success and not self.payload_type:
            logger.warning("Immutable ResponseContext (Success) missing 'payload_type'. Strategy will likely default to 'generic'.")
        if not self.status_is_success and not self.internal_error_details:
            logger.debug("Immutable ResponseContext (Error) has empty 'internal_error_details' dict.")
        if self.status_is_success and self.internal_error_details:
            logger.warning("Immutable ResponseContext (Success) has populated 'internal_error_details'.")
        if not self.status_is_success and (self.payload_type or self.payload_data):
            logger.warning("Immutable ResponseContext (Error) has populated 'payload_type' or 'payload_data'.")


# --------------------------------------------------------------------------
# Component 2: ResponseContextBuilder (The "Configurator")
# --------------------------------------------------------------------------

class ResponseContextBuilder:
    """
    Fluent API for configuring and creating an immutable `ResponseContext` DTO.

    This builder collects response configuration step-by-step and performs
    essential validation in its `build()` method before constructing the final,
    immutable DTO used by the `ResponsePipeline`.
    """

    def __init__(self):
        """Initializes the builder with an empty internal state dictionary."""
        self._data: Dict[str, Any] = {
            "metadata": {},
            "payload_data": {},
            "internal_error_details": {}
        }
        logger.debug("ResponseContextBuilder initialized.")

    def with_message(self, message: str) -> "ResponseContextBuilder":
        """
        Sets the mandatory client-facing message.

        Args:
            message: The non-empty message string.

        Returns: Self for chaining.
        Raises: TypeError, ValueError for invalid input.
        """
        if not isinstance(message, str):
            raise TypeError("Response message must be a non-empty string.")
        if not message.strip():
            raise ValueError("Response message cannot be empty or whitespace.")
        self._data["message"] = message
        return self

    def with_success_status(self) -> "ResponseContextBuilder":
        """
        Sets status to success (True). Clears any prior error details.

        Returns: Self for chaining.
        """
        self._data["status_is_success"] = True
        self._data["internal_error_details"] = {} # Ensure consistency
        logger.debug("Builder status set to SUCCESS.")
        return self

    def with_error_status(
        self,
        error_details: Dict[str, Any]
    ) -> "ResponseContextBuilder":
        """
        Sets status to error (False) and provides raw internal error details.
        Clears any prior success payload details.

        Args:
            error_details: Dictionary containing raw data for `ErrorDetails` model.

        Returns: Self for chaining.
        Raises: TypeError if error_details is not a dict.
        """
        if not isinstance(error_details, dict):
            raise TypeError("Argument 'error_details' must be a dictionary.")
        self._data["status_is_success"] = False
        self._data["internal_error_details"] = error_details
        self._data["payload_type"] = None # Ensure consistency
        self._data["payload_data"] = {}
        logger.debug(f"Builder status set to ERROR with details: {error_details}")
        return self

    def with_metadata(self, **kwargs: Any) -> "ResponseContextBuilder":
        """
        Adds key-value pairs to the shared metadata dictionary.
        Essential for `action_name`, `correlation_id`.

        Args:
           **kwargs: Metadata key-value pairs. Keys must be strings.

        Returns: Self for chaining.
        """
        for key, value in kwargs.items():
             if not isinstance(key, str):
                  logger.warning(f"Metadata key '{key}' is not a string. Skipping.")
                  continue
             # Consider adding JSON serializability check here if needed
             self._data["metadata"][key] = value
        logger.debug(f"Builder metadata updated with: {kwargs.keys()}")
        return self

    def with_payload(
        self,
        payload_type: str,
        payload_data: Dict[str, Any]
    ) -> "ResponseContextBuilder":
        """
        Sets the internal success payload type and raw data dictionary.
        Used only when status is success.

        Args:
            payload_type: String key (e.g., "agent", "pipeline") identifying
                          the `InternalPayload` model to use.
            payload_data: Raw data dictionary for the payload model constructor.

        Returns: Self for chaining.
        Raises: TypeError for invalid input types.
        """
        if not isinstance(payload_type, str) or not payload_type.strip():
            raise TypeError("payload_type must be a non-empty string identifier.")
        if not isinstance(payload_data, dict):
            raise TypeError("payload_data must be a dictionary.")
        self._data["payload_type"] = payload_type
        self._data["payload_data"] = payload_data
        logger.debug(f"Builder payload set: type='{payload_type}'")
        return self

    def with_command_context(
        self,
        context: CommandContext
    ) -> "ResponseContextBuilder":
        """
        Attaches optional originating command context.

        Args:
            context: An instance of `CommandContext`.

        Returns: Self for chaining.
        Raises: TypeError if context is not a `CommandContext`.
        """
        if not isinstance(context, CommandContext):
             # Allow placeholder during development if needed, but enforce in production
             # raise TypeError("context must be an instance of CommandContext")
             logger.warning(f"Provided command context is not an instance of CommandContext (type: {type(context)}).")
             pass # Or raise TypeError in strict mode
        self._data["command_context"] = context
        logger.debug("Builder command context attached.")
        return self

    def build(self) -> ResponseContext:
        """
        Validates collected state and constructs the immutable `ResponseContext` DTO.

        Returns:
            The validated, immutable `ResponseContext` instance.

        Raises:
            ContextValidationError: If mandatory fields (`status_is_success`, `message`)
                                    are missing or fundamental inconsistencies exist.
        """
        logger.debug("Attempting to build ResponseContext...")
        # --- Mandatory Field Validation ---
        status_set = self._data.get("status_is_success")
        if status_set is None:
            logger.error("Validation failed: Response status was not set.")
            raise ContextValidationError(
                "Response status must be set via .with_success_status() or .with_error_status()."
            )
        if self._data.get("message") is None:
            logger.error("Validation failed: Response message was not set.")
            raise ContextValidationError("Response message must be set via .with_message().")

        # --- Consistency Checks & Defaulting ---
        built_data = self._data.copy() # Work on a copy

        if status_set is True:
            # Ensure error details are cleared on success path
            if built_data.get("internal_error_details"):
                logger.warning("Building success context, clearing provided error details.")
                built_data["internal_error_details"] = {}
            # Default payload type if not explicitly set on success
            if not built_data.get("payload_type"):
                logger.info("Success context: No payload_type set, defaulting to 'generic'.")
                built_data["payload_type"] = "generic"
                # Ensure payload_data conforms to GenericPayload structure { "data": {...} }
                # Only wrap if 'data' key isn't already the top-level structure
                current_payload_data = built_data.get("payload_data", {})
                if not isinstance(current_payload_data, dict) or 'data' not in current_payload_data:
                     built_data["payload_data"] = {"data": current_payload_data}

        elif status_set is False:
            # Ensure payload details are cleared on error path
             if built_data.get("payload_type") or built_data.get("payload_data"):
                  logger.warning("Building error context, clearing provided payload info.")
                  built_data["payload_type"] = None
                  built_data["payload_data"] = {}
             # Ensure internal_error_details exists, even if empty
             if "internal_error_details" not in built_data:
                  built_data["internal_error_details"] = {}

        # --- Final Construction ---
        try:
            # Create the immutable DTO from the validated and defaulted data
            context = ResponseContext(**built_data)
            logger.debug(f"ResponseContext built successfully: Success={context.status_is_success}")
            return context
        except TypeError as e:
            # Catch potential errors during dataclass construction (e.g., unexpected kwargs)
            logger.error(f"Internal error creating ResponseContext DTO: {e}", exc_info=True)
            raise ContextValidationError(f"Failed to construct ResponseContext: {e}") from e


# --------------------------------------------------------------------------
# Component 3: IResponseBuildStrategy (The "How-to-Execute")
# --------------------------------------------------------------------------

# --- A. Internal Build Strategies ---

class IInternalBuildStrategy(ABC):
    """Interface defining the contract for internal response build strategies."""
    @abstractmethod
    def build(self, context: ResponseContext) -> InternalResponse:
        """Constructs and returns an InternalResponse from the context."""
        raise NotImplementedError

class DefaultInternalBuildStrategy(IInternalBuildStrategy):
    """
    Standard strategy to build a *new* InternalResponse from the ResponseContext
    using the InternalResponseFactory and validating against Pydantic models.
    """
    DEFAULT_PAYLOAD_MAP: Dict[str, Type[InternalPayload]] = {
        "agent": AgentPayload,
        "pipeline": PipelinePayload,
        "session": SessionPayload,
        "project": ProjectPayload,
        "generic": GenericPayload
        # Register new payload types here
    }

    def __init__(
        self,
        factory: InternalResponseFactory,
        payload_map: Optional[Dict[str, Type[InternalPayload]]] = None
    ):
        """Injects factory and payload type mapping."""
        if not isinstance(factory, InternalResponseFactory):
             # Check if it's the dummy placeholder due to import error
             if factory.__class__.__name__ == 'InternalResponseFactory' and not hasattr(factory, 'create_success'):
                  raise TypeError("FATAL: Real InternalResponseFactory could not be imported. Cannot proceed.")
             elif not isinstance(factory, InternalResponseFactory):
                raise TypeError("factory must be an instance of InternalResponseFactory.")
        self._factory = factory
        self._payload_map = payload_map if payload_map is not None else self.DEFAULT_PAYLOAD_MAP
        self._validate_payload_map()
        logger.debug(f"DefaultInternalBuildStrategy initialized with map keys: {list(self._payload_map.keys())}")

    def _validate_payload_map(self):
        """Ensures map values are valid InternalPayload subclasses."""
        base_payload_type = InternalPayload # Cache the base type
        if not hasattr(base_payload_type, '__subclasses__'): # If it's a dummy
             logger.warning("InternalPayload appears to be a placeholder; skipping detailed payload map validation.")
             return
        for key, model_type in self._payload_map.items():
            if not (isinstance(model_type, type) and issubclass(model_type, base_payload_type)):
                raise ValueError(f"Invalid type in payload_map for key '{key}'. Expected subclass of InternalPayload, got {model_type}.")

    def _build_payload_from_context(self, context: ResponseContext) -> InternalPayload:
        """Helper to create and validate the Pydantic InternalPayload model."""
        payload_type_key = context.payload_type
        if not payload_type_key:
            raise StrategyExecutionError("Invalid context for success: payload_type is missing.")

        PayloadModel = self._payload_map.get(payload_type_key)
        if not PayloadModel:
            raise StrategyExecutionError(f"Invalid configuration: Unknown payload_type '{payload_type_key}'.")

        payload_data = context.payload_data or {}
        try:
            # --- Pydantic Validation ---
            payload_instance = PayloadModel(**payload_data)
            logger.debug(f"Validated payload type: {payload_type_key}")
            return payload_instance
        except ValidationError as e:
            logger.error(f"Pydantic validation failed for payload_type '{payload_type_key}' with data: {payload_data}. Errors: {e.errors()}")
            raise StrategyExecutionError(f"Invalid data for payload type '{payload_type_key}': {e.errors()}") from e
        except TypeError as e:
             logger.error(f"TypeError during payload construction for '{payload_type_key}': {e}", exc_info=True)
             raise StrategyExecutionError(f"Incorrect data structure/args for '{payload_type_key}': {e}") from e

    def build(self, context: ResponseContext) -> InternalResponse:
        """Builds InternalSuccessResponse or InternalErrorResponse."""
        if context.status_is_success:
            logger.debug("DefaultInternalBuildStrategy: Building success response.")
            try:
                payload = self._build_payload_from_context(context)
                return self._factory.create_success(payload=payload, metadata=context.metadata)
            except StrategyExecutionError:
                 raise # Propagate specific errors
            except Exception as e:
                 logger.exception("Unexpected error during success payload processing.")
                 raise StrategyExecutionError(f"Failed to build internal success response: {e}") from e
        else:
            logger.debug("DefaultInternalBuildStrategy: Building error response.")
            try:
                error_details_data = context.internal_error_details or {}
                if not error_details_data:
                     # Create minimal ErrorDetails if dict is empty
                     logger.warning("Error status but internal_error_details empty. Creating minimal ErrorDetails.")
                     error_details_data = {"code": "UNKNOWN_ERROR", "message": context.message or "Unspecified error"}

                # --- Pydantic Validation ---
                error_details = ErrorDetails(**error_details_data)
                logger.debug("Validated ErrorDetails.")
                return self._factory.create_error(error_details=error_details, metadata=context.metadata)
            except ValidationError as e:
                logger.critical(f"CRITICAL: Pydantic validation failed constructing ErrorDetails: {e.errors()}. Raw: {context.internal_error_details}. Falling back.", exc_info=True)
                failsafe_error = ErrorDetails(
                    code="INTERNAL_ERROR_CONSTRUCTION_FAILURE",
                    message="Internal error: Failed to construct valid error details.",
                    severity="CRITICAL",
                    correlation_id=context.metadata.get("correlation_id", "UNKNOWN"),
                    details={"validation_errors": e.errors(), "original_context_message": context.message}
                )
                return self._factory.create_error(error_details=failsafe_error, metadata=context.metadata)
            except TypeError as e:
                 logger.error(f"TypeError during ErrorDetails construction: {e}", exc_info=True)
                 raise StrategyExecutionError(f"Incorrect data structure/args for ErrorDetails: {e}") from e
            except Exception as e:
                 logger.exception("Unexpected error during error details processing.")
                 raise StrategyExecutionError(f"Failed to build internal error response: {e}") from e


class ExistingInternalBuildStrategy(IInternalBuildStrategy):
    """Strategy that returns a pre-existing InternalResponse instance."""
    def __init__(self, existing_response: InternalResponse):
        """Stores the pre-built response."""
        # Ensure it's one of the valid Pydantic models
        if not isinstance(existing_response, (InternalSuccessResponse, InternalErrorResponse)):
             # Check for dummy placeholder due to import error
             if type(existing_response).__name__ == 'InternalResponse':
                  raise TypeError("FATAL: Real InternalResponse models could not be imported.")
             else:
                raise TypeError(f"existing_response must be InternalSuccessResponse or InternalErrorResponse, got {type(existing_response).__name__}")
        self._existing_response = existing_response
        logger.debug(f"ExistingInternalBuildStrategy initialized with {type(existing_response).__name__}")

    def build(self, context: ResponseContext) -> InternalResponse:
        """Returns the stored response, ignoring the context currently."""
        logger.debug("ExistingInternalBuildStrategy returning pre-built response.")
        # Future: Could merge context.message/metadata into a copy if needed
        return self._existing_response


# --- B. Client Build Strategies ---

class IClientBuildStrategy(ABC):
    """Interface defining the contract for client response build strategies."""
    @abstractmethod
    def build(
        self,
        context: ResponseContext,
        internal_response: InternalResponse
    ) -> ClientResponseUnion:
        """Constructs and returns a ClientResponseUnion."""
        raise NotImplementedError


class AdapterClientBuildStrategy(IClientBuildStrategy):
    """
    Primary strategy for building the client view using an injected ResponseAdapter
    for translation and the ClientResponseFactory for final construction.
    """
    def __init__(
        self,
        adapter: ResponseAdapter,
        client_factory: ClientResponseFactory
    ):
        """Injects the adapter and client factory."""
        if not isinstance(adapter, ResponseAdapter):
             # Allow ABCMeta if ResponseAdapter is just an interface placeholder
             if not isinstance(type(adapter), type(ABC)):
                 raise TypeError("adapter must implement the ResponseAdapter interface.")
        if not isinstance(client_factory, ClientResponseFactory):
             if client_factory.__class__.__name__ == 'ClientResponseFactory' and not hasattr(client_factory, 'create_success'):
                 raise TypeError("FATAL: Real ClientResponseFactory could not be imported.")
             elif not isinstance(client_factory, ClientResponseFactory):
                 raise TypeError("client_factory must be an instance of ClientResponseFactory.")

        self._adapter = adapter
        self._client_factory = client_factory
        logger.debug("AdapterClientBuildStrategy initialized.")

    def build(
        self,
        context: ResponseContext,
        internal_response: InternalResponse
    ) -> ClientResponseUnion:
        """Orchestrates translation via adapter and construction via factory."""
        action_name = context.metadata.get("action_name", "unknown_action")
        correlation_id = context.metadata.get("correlation_id") # May be None

        # --- Prepare Shared Response Metadata (Validate Once) ---
        try:
             metadata_dict = context.metadata or {}
             # Validate against the Pydantic model
             response_metadata = ResponseMetadata(**metadata_dict)
        except ValidationError as e:
             logger.warning(f"Invalid shared metadata for action '{action_name}'. Errors: {e.errors()}. Using default.", exc_info=True)
             response_metadata = ResponseMetadata() # Use default

        try:
            # --- Delegate to Adapter based on Internal Response ---
            if internal_response.is_success:
                logger.debug(f"Adapter strategy: Translating internal success for '{action_name}'.")
                # Adapter translates payload to UI components
                display_list = self._adapter.translate_payload_to_display(
                    internal_response.payload
                )
                # Factory creates the success envelope
                client_response = self._client_factory.create_success(
                    action_name=action_name,
                    message=context.message,
                    metadata=response_metadata,
                    display=display_list
                )
                logger.debug(f"Adapter strategy: Created ClientSuccessResponse for '{action_name}'.")
                return client_response
            else:
                logger.debug(f"Adapter strategy: Translating internal error for '{action_name}'.")
                # Adapter translates internal error to safe client error
                client_error = self._adapter.translate_error_to_client_error(
                    internal_response.error
                )
                # Factory creates the error envelope
                client_response = self._client_factory.create_error(
                    action_name=action_name,
                    metadata=response_metadata,
                    error=client_error
                )
                logger.debug(f"Adapter strategy: Created ClientErrorResponse for '{action_name}'.")
                return client_response

        except Exception as translation_exception:
            # --- Failsafe Handling for Translation Errors ---
            logger.exception(
                f"CRITICAL: ResponseAdapter failed during translation for action '{action_name}'. Error: {translation_exception}"
            )
            try:
                # Attempt to get a structured error via adapter's fallback
                fallback_client_error = self._adapter.translate_exception(translation_exception, context)
                logger.warning(f"Adapter translation failed. Using fallback error for '{action_name}'.")
                return self._client_factory.create_error(
                    action_name=action_name,
                    metadata=response_metadata,
                    error=fallback_client_error
                )
            except Exception as fallback_adapter_exception:
                # --- Ultimate Failsafe ---
                logger.critical(f"FATAL: Adapter's translate_exception also failed! Error: {fallback_adapter_exception}. Returning hardcoded error.", exc_info=True)
                # Construct a minimal, guaranteed-safe error
                ultimate_failsafe_error = GenericClientError(
                     correlation_id=correlation_id or "UNKNOWN_CORRELATION_ID",
                     message="A critical server error occurred generating the response. Please contact support.",
                     code="E-PIPELINE-TRANSLATION-CRITICAL",
                     severity="ERROR"
                )
                return self._client_factory.create_error(
                     action_name=action_name,
                     metadata=response_metadata,
                     error=ultimate_failsafe_error
                )


# --------------------------------------------------------------------------
# Component 4: ResponsePipeline (The "Orchestrator")
# --------------------------------------------------------------------------

class ResponsePipeline:
    """
    Stateless orchestrator that executes the response generation process by
    composing and running internal and client build strategies using a
    `ResponseContext`. Replaces the old monolithic `MixResponseBuilder`.
    """

    def __init__(
        self,
        internal_strategy: IInternalBuildStrategy,
        client_strategy: IClientBuildStrategy
    ):
        """Initializes the pipeline with specific build strategies."""
        # Runtime checks for strategy interfaces
        if not isinstance(internal_strategy, IInternalBuildStrategy):
             # Allow ABCMeta if IInternalBuildStrategy is just an interface placeholder
             if not isinstance(type(internal_strategy), type(ABC)):
                 raise TypeError("internal_strategy must implement IInternalBuildStrategy.")
        if not isinstance(client_strategy, IClientBuildStrategy):
             if not isinstance(type(client_strategy), type(ABC)):
                 raise TypeError("client_strategy must implement IClientBuildStrategy.")

        self._internal_strategy = internal_strategy
        self._client_strategy = client_strategy
        logger.info(f"ResponsePipeline initialized with Strategies: Internal={type(internal_strategy).__name__}, Client={type(client_strategy).__name__}")

    def execute(self, context: ResponseContext) -> MixResponse:
        """
        Executes the internal and client build strategies sequentially and
        combines the results into a final, validated `MixResponse`.

        Args:
            context: The immutable `ResponseContext` DTO.

        Returns: The final `MixResponse` Pydantic model.
        Raises: TypeError, ResponsePipelineError, MixResponseValidationError.
        """
        if not isinstance(context, ResponseContext):
             raise TypeError("ResponsePipeline.execute() requires a valid ResponseContext instance.")

        logger.debug(f"ResponsePipeline starting execution for action: {context.metadata.get('action_name', 'N/A')}")

        try:
            # --- Stage 1: Execute Internal Build Strategy ---
            logger.debug(f"Executing internal strategy: {type(self._internal_strategy).__name__}...")
            internal_response = self._internal_strategy.build(context)
            if not isinstance(internal_response, (InternalSuccessResponse, InternalErrorResponse)):
                 # Check for dummy placeholder due to import error
                 if type(internal_response).__name__ == 'InternalResponse':
                      raise StrategyExecutionError("FATAL: Real InternalResponse models could not be imported.")
                 else:
                    logger.error("Internal strategy returned unexpected type: %s", type(internal_response))
                    raise StrategyExecutionError("Internal strategy didn't return InternalSuccessResponse or InternalErrorResponse.")
            logger.debug(f"Internal strategy completed. Success={internal_response.is_success}")

            # --- Stage 2: Execute Client Build Strategy ---
            logger.debug(f"Executing client strategy: {type(self._client_strategy).__name__}...")
            client_response = self._client_strategy.build(context, internal_response)
            if not isinstance(client_response, (ClientSuccessResponse, ClientErrorResponse)):
                 if type(client_response).__name__ == 'ClientResponseUnion':
                      raise StrategyExecutionError("FATAL: Real ClientResponse models could not be imported.")
                 else:
                     logger.error("Client strategy returned unexpected type: %s", type(client_response))
                     raise StrategyExecutionError("Client strategy didn't return ClientSuccessResponse or ClientErrorResponse.")
            logger.debug(f"Client strategy completed. Success={client_response.is_success}")

            # --- Stage 3: Combine and Validate Final Wrapper ---
            logger.debug("Combining results into final MixResponse...")
            # The MixResponse Pydantic constructor performs final validation
            final_response = MixResponse(
                internal_response=internal_response,
                client_response=client_response
            )
            logger.info(f"ResponsePipeline execution successful for action: {context.metadata.get('action_name', 'N/A')}. Result: {final_response!r}")
            return final_response

        # --- Error Handling ---
        except (StrategyExecutionError, ContextValidationError, MixResponseValidationError) as known_error:
            # Re-raise known pipeline/validation errors directly
            logger.error(f"Pipeline execution failed: {known_error}", exc_info=False)
            raise known_error # Keep original type
        except Exception as unexpected_error:
            # Wrap unexpected errors
            logger.critical(f"CRITICAL: Unhandled exception during ResponsePipeline execution: {unexpected_error}", exc_info=True)
            raise ResponsePipelineError(f"Unexpected pipeline failure: {unexpected_error}") from unexpected_error

