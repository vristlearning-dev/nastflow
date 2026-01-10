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
    an internal or client response is actually constructed.
4.  **Execution (The "Executor"):** `ResponsePipeline`
    The orchestration engine that composes and executes the strategies.
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Type
from pydantic import ValidationError

# --- Import Core Refactored Pydantic Models ---
# These are the new models we designed in previous steps.

# Factories (from factory.py)
# Assuming factory.py is in the same directory or adjust import path

from PyNast.ResponseAdapter.builders import ClientResponseFactory, InternalResponseFactory
# Final Wrapper (from mix.py)

from PyNast.ResponseAdapter.models import MixResponse, MixResponseValidationError
# from PyNast.actions.models import Action
from PyNast.utils.context import CommandContext

# Internal Models (from internal_response.py)

from PyNast.ResponseAdapter.models import (
    InternalResponse,
    ErrorDetails,
    InternalSuccessResponse, # Added for type checking
    InternalErrorResponse   # Added for type checking
)

from PyNast.ResponseAdapter.models.response.internal import (
    InternalPayload, GenericPayload, AgentPayload, PipelinePayload, SessionPayload, ProjectPayload
  
)

from PyNast.ResponseAdapter.models.response.client import (
    ClientError, ClientResponseUnion
)

# Client Models (from client_response_refactored.py)
from PyNast.ResponseAdapter.models import (
    DisplaySection,
    GenericClientError,
    DataOperationError,
    ResponseMetadata,
    ClientSuccessResponse, # Added for type checking
    ClientErrorResponse    # Added for type checking
)


# --- Placeholders & Interfaces ---
# These represent required dependencies for a complete system.

logger = logging.getLogger(__name__)


class ResponseAdapter(ABC):
    """
    Abstract Base Class (Interface) for the Response Adapter.

    This is the *critical missing component* from our task list that needs
    a concrete implementation elsewhere in the system. Its primary role is
    to handle the complex translation logic between internal data models and
    client-facing UI representations, ensuring safety and appropriate abstraction.

    The `AdapterClientBuildStrategy` relies on a concrete implementation of
    this interface being injected.
    """

    @abstractmethod
    def translate_payload_to_display(
        self,
        payload: InternalPayload
    ) -> List[DisplaySection]:
        """
        Translates a strongly-typed internal payload (like `AgentPayload`,
        `PipelinePayload`, etc.) into an ordered list of `DisplaySection`
        objects suitable for rendering in the client UI.

        Args:
            payload: The validated Pydantic model representing the internal
                     data from a successful operation.

        Returns:
            A list of `DisplaySection` instances.

        Raises:
            NotImplementedError: If the specific payload type is not handled.
            Exception: For any unexpected errors during translation.
        """
        pass

    @abstractmethod
    def translate_error_to_client_error(
        self,
        error: ErrorDetails
    ) -> ClientError:
        """
        Translates an internal `ErrorDetails` object into a safe, client-facing
        `ClientError` union member (e.g., `GenericClientError`, `DataOperationError`).

        This is a security-critical step. It *must* filter out sensitive
        internal details (like stack traces, internal IDs, specific class names)
        and map internal error codes/types to public-facing ones.

        Args:
            error: The validated Pydantic model containing internal error details.

        Returns:
            A validated Pydantic model from the `ClientError` union.
        """
        pass

    @abstractmethod
    def translate_exception(
        self,
        exc: Exception,
        context: "ResponseContext"
    ) -> ClientError:
        """
        Acts as a robust fallback mechanism. It translates an unexpected Python
        exception caught during the response pipeline (e.g., an error within
        the adapter itself or a strategy) into a safe, generic `ClientError`.

        This ensures the client always receives a structured error, even for
        unhandled server issues. It should log the original exception internally
        for debugging.

        Args:
            exc: The raw Python exception that occurred.
            context: The `ResponseContext` DTO, providing context like metadata
                     (especially `correlation_id` if available).

        Returns:
            A generic `ClientError` (likely `GenericClientError`) instance.
        """
        pass


class ResponsePipelineError(Exception):
    """
    Custom base exception raised by the Response Pipeline framework for
    configuration, validation, or execution errors within the pipeline itself.
    """
    pass

class ContextValidationError(ResponsePipelineError):
    """
    Raised by `ResponseContextBuilder` if mandatory fields are missing.
    """
    pass

class StrategyExecutionError(ResponsePipelineError):
    """
    Raised by strategies if they encounter an error during their `build` process.
    """
    pass


# --------------------------------------------------------------------------
# Component 1: ResponseContext (The "What" / DTO)
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class ResponseContext:
    """
    A pure, immutable Data Transfer Object (DTO) holding all the raw materials
    ("what") required to build a complete `MixResponse`.

    It replaces the old mutable state classes (`_...Payload`, `_...Attributes`)
    and serves as the single, consistent data structure passed between the
    `ResponseContextBuilder` and the various `IResponseBuildStrategy` implementations.

    Being immutable (`frozen=True`) ensures that strategies cannot accidentally
    modify the context, promoting predictable execution flow.

    Attributes:
        message (str): The primary human-readable message intended for the client.
        status_is_success (bool): Indicates the overall outcome (True for success,
                                  False for error).
        metadata (Dict[str, Any]): Shared metadata relevant to both internal
                                   processing and client display (e.g.,
                                   `action_name`, `correlation_id`).
        payload_type (Optional[str]): A string key (e.g., "agent", "pipeline") used by
                                      `DefaultInternalBuildStrategy` to determine which
                                      Pydantic `InternalPayload` model to construct.
                                      Should be set only for successful responses.
        payload_data (Dict[str, Any]): The raw data dictionary used to construct the
                                       corresponding `InternalPayload` model.
                                       Should contain data only for successful responses.
        internal_error_details (Optional[Dict[str, Any]]): The raw dictionary representing
                                       the internal error details, *before* parsing into
                                       the `ErrorDetails` Pydantic model. Should contain
                                       data only for error responses.
        command_context (Optional[CommandContext]): Optional contextual information
                                       about the originating command or request.
    """
    message: str
    status_is_success: bool
    metadata: Dict[str, Any] = field(default_factory=dict)
    payload_type: Optional[str] = None
    payload_data: Dict[str, Any] = field(default_factory=dict)
    internal_error_details: Dict[str, Any] = field(default_factory=dict)
    command_context: Optional[CommandContext] = None

    def __post_init__(self):
        # Basic sanity checks after initialization
        if self.status_is_success and not self.payload_type:
            # Although the builder defaults, adding a check here adds robustness
            logger.warning("ResponseContext created for success but payload_type is missing.")
        if not self.status_is_success and not self.internal_error_details:
            logger.warning("ResponseContext created for error but internal_error_details is empty.")


    def __repr__(self) -> str:
        return (
            f"ResponseContext(message='{self.message}', "
            f"status_is_success={self.status_is_success}, "
            f"metadata={self.metadata}, payload_type='{self.payload_type}', "
            f"payload_data={self.payload_data}, "
            f"internal_error_details={self.internal_error_details}, "
            f"command_context={self.command_context})"
        )

    def __str__(self) -> str:
        status = "SUCCESS" if self.status_is_success else "ERROR"
        details = ""
        if self.status_is_success:
            details = f"Payload Type: {self.payload_type}, Data Keys: {list(self.payload_data.keys())}"
        else:
            details = f"Error Code: {self.internal_error_details.get('code', 'N/A')}"
        
        return (
            f"ResponseContext [Status: {status}] - '{self.message}' "
            f"(Action: {self.metadata.get('action_name', 'N/A')}, {details})"
        )


# --------------------------------------------------------------------------
# Component 2: ResponseContextBuilder (The "Configurator")
# --------------------------------------------------------------------------

class ResponseContextBuilder:
    """
    A fluent API (the "Configurator") responsible *only* for constructing
    an immutable `ResponseContext` instance.

    It provides a user-friendly, chainable interface for services to specify
    all the necessary data for a response, decoupling the *configuration* of
    the response from its actual *construction* and *translation*.
    """

    def __init__(self):
        """Initializes a new builder with an empty internal data dictionary."""
        # We use a mutable internal dictionary to collect state before
        # creating the final immutable ResponseContext.
        self._data: Dict[str, Any] = {
            "metadata": {},
            "payload_data": {},
            "internal_error_details": {}
        }

    def with_message(self, message: str) -> "ResponseContextBuilder":
        """
        Sets the primary human-readable message for the response. This message
        will typically be displayed to the end-user.

        Args:
            message: The response message string.

        Returns:
            The builder instance for chaining.
        """
        if not isinstance(message, str):
            raise TypeError("Message must be a string.")
            
        # FIX: Add robust validation for empty or whitespace-only strings
        if not message or message.isspace():
            raise ValueError("Message cannot be empty or just whitespace.")
            
        self._data["message"] = message
        return self

    def with_success_status(self) -> "ResponseContextBuilder":
        """
        Sets the overall response status to indicate success (True).

        Returns:
            The builder instance for chaining.
        """
        self._data["status_is_success"] = True
        # Ensure error details are cleared if success is set after error
        self._data["internal_error_details"] = {}
        return self

    def with_error_status(
        self,
        error_details: Dict[str, Any]
    ) -> "ResponseContextBuilder":
        """
        Sets the overall response status to indicate error (False) and provides
        the raw internal error details dictionary.

        Args:
            error_details: A dictionary containing internal error information
                           (e.g., from a caught exception's `get_error()` method).
                           This will later be parsed into an `ErrorDetails` model.

        Returns:
            The builder instance for chaining.

        Raises:
            TypeError: If error_details is not a dictionary.
        """
        if not isinstance(error_details, dict):
            raise TypeError("error_details must be a dictionary.")
        self._data["status_is_success"] = False
        self._data["internal_error_details"] = error_details
        # Ensure payload is cleared if error is set after success
        self._data["payload_type"] = None
        self._data["payload_data"] = {}
        return self

    def with_metadata(self, **kwargs: Any) -> "ResponseContextBuilder":
        """
        Adds or updates key-value pairs in the shared metadata dictionary.
        This metadata is accessible to all strategies and the final response.

        Args:
            **kwargs: Arbitrary keyword arguments to add as metadata.

        Returns:
            The builder instance for chaining.
        """
        self._data["metadata"].update(kwargs)
        return self

    def with_payload(
        self,
        payload_type: str,
        payload_data: Dict[str, Any]
    ) -> "ResponseContextBuilder":
        """
        Sets the internal payload details for a successful response. This method
        replaces all the specific `with_internal_...` methods of the old builder.

        Args:
            payload_type: A string key identifying the type of payload
                          (e.g., "agent", "pipeline", "generic"). This key is used by
                          `DefaultInternalBuildStrategy` to select the correct
                          Pydantic `InternalPayload` model.
            payload_data: A dictionary containing the actual data required to
                          instantiate the specified `InternalPayload` model.

        Returns:
            The builder instance for chaining.

        Raises:
            TypeError: If payload_type is not a string or payload_data is not a dict.
        """
        if not isinstance(payload_type, str):
            raise TypeError("payload_type must be a string identifier.")
        if not isinstance(payload_data, dict):
            raise TypeError("payload_data must be a dictionary.")
        self._data["payload_type"] = payload_type
        self._data["payload_data"] = payload_data
        return self

    def with_command_context(
        self,
        context: CommandContext
    ) -> "ResponseContextBuilder":
        """
        Attaches optional contextual information about the originating command
        or request (e.g., user info, request ID).

        Args:
            context: An instance of the `CommandContext` DTO.

        Returns:
            The builder instance for chaining.
        """
        if not isinstance(context, CommandContext):
             # Basic type check assuming CommandContext is defined
             pass
        self._data["command_context"] = context
        return self

    def build(self) -> ResponseContext:
        """
        Validates the collected data and constructs the final, immutable
        `ResponseContext` DTO.

        Returns:
            An immutable `ResponseContext` instance.

        Raises:
            ContextValidationError: If mandatory fields like status or message
                                     are missing.
        """
        # --- Pre-build Validation ---
        status_set = self._data.get("status_is_success")
        if status_set is None:
            raise ContextValidationError(
                "Response status must be set using with_success_status() or with_error_status()."
            )
        if self._data.get("message") is None:
            raise ContextValidationError("Response message must be set using with_message().")

        # --- Defaulting Logic ---
        if status_set is True and not self._data.get("payload_type"):
            logger.debug( # Changed from warning to debug as it's an expected default
                "Building success context with no explicit payload_type. Defaulting to 'generic'."
            )
            self._data["payload_type"] = "generic"
            # Ensure payload_data exists for GenericPayload structure
            if "data" not in self._data.get("payload_data", {}):
                 self._data["payload_data"] = {"data": self._data.get("payload_data", {})}

        # --- Final Construction ---
        try:
            return ResponseContext(**self._data)
        except TypeError as e:
            # Catch potential issues during dataclass construction
            logger.error(f"Error creating ResponseContext: {e}")
            raise ContextValidationError(f"Invalid data for ResponseContext: {e}") from e


# --------------------------------------------------------------------------
# Component 3: IResponseBuildStrategy (The "How-to-Execute")
# --------------------------------------------------------------------------

# --- A. Internal Build Strategies ---

class IInternalBuildStrategy(ABC):
    """
    Abstract Base Class (Interface) for all internal response build strategies.
    Defines the contract for creating an `InternalResponse` (our Pydantic model)
    based on a provided `ResponseContext`.
    """

    @abstractmethod
    def build(self, context: ResponseContext) -> InternalResponse:
        """
        Builds and returns an `InternalResponse` based on the provided context.

        Args:
            context: The immutable DTO containing all raw data and configuration
                     needed to build the response.

        Returns:
            An instance of `InternalSuccessResponse` or `InternalErrorResponse`.

        Raises:
            StrategyExecutionError: If the strategy fails during execution.
        """
        pass


class DefaultInternalBuildStrategy(IInternalBuildStrategy):
    """
    The standard strategy for building a *new* `InternalResponse`. It uses the
    injected `InternalResponseFactory` and translates the data from the
    `ResponseContext` DTO into the appropriate strongly-typed Pydantic
    `InternalPayload` model or `ErrorDetails` model.
    """

    def __init__(
        self,
        factory: InternalResponseFactory,
        payload_map: Optional[Dict[str, Type[InternalPayload]]] = None
    ):
        """
        Initializes the strategy with the necessary factory and payload mapping.

        Args:
            factory: The `InternalResponseFactory` instance used to create the
                     final Pydantic response envelope.
            payload_map: A dictionary mapping string keys (from
                         `ResponseContext.payload_type`) to the corresponding Pydantic
                         `InternalPayload` model classes (e.g.,
                         `{"agent": AgentPayload, "pipeline": PipelinePayload}`).
                         If None, a default map is used.
        """
        if not isinstance(factory, InternalResponseFactory):
            raise TypeError("factory must be an instance of InternalResponseFactory")
        self._factory = factory

        # Establish the mapping from string identifiers to Payload classes
        self._payload_map = payload_map if payload_map is not None else {
            "agent": AgentPayload,
            "pipeline": PipelinePayload,
            "session": SessionPayload,
            "project": ProjectPayload,
            "generic": GenericPayload
            # Add other payload types here as needed
        }
        logger.debug(f"DefaultInternalBuildStrategy initialized with payload map: {list(self._payload_map.keys())}")

    def _build_payload_from_context(
        self,
        context: ResponseContext
    ) -> InternalPayload:
        """
        Internal helper to translate the raw `payload_data` from the
        `ResponseContext` into a validated Pydantic `InternalPayload` instance
        based on the `payload_type`.

        Args:
            context: The `ResponseContext` DTO.

        Returns:
            A validated Pydantic `InternalPayload` instance.

        Raises:
            StrategyExecutionError: If `payload_type` is unknown or if the
                                    `payload_data` fails Pydantic validation
                                    for the selected model.
        """
        payload_type_key = context.payload_type
        if not payload_type_key: # Should have been defaulted by builder, but check defensively
            logger.warning("payload_type missing in context, defaulting to 'generic'.")
            payload_type_key = "generic"

        PayloadModel = self._payload_map.get(payload_type_key)

        if not PayloadModel:
            logger.error(f"Unknown payload_type key '{payload_type_key}' provided in ResponseContext.")
            raise StrategyExecutionError(
                f"Invalid configuration: Unknown payload_type '{payload_type_key}'."
            )

        payload_data = context.payload_data
        # Special handling for generic payload structure
        if PayloadModel is GenericPayload and "data" not in payload_data:
            payload_data = {"data": payload_data}

        try:
            # --- Pydantic Validation ---
            # This is where the raw dict becomes a strongly-typed object.
            payload_instance = PayloadModel(**payload_data)
            logger.debug(f"Successfully built payload of type: {payload_type_key}")
            return payload_instance
        except ValidationError as e:
            logger.error(
                f"Pydantic validation failed for payload_type '{payload_type_key}' "
                f"with data {payload_data}. Errors: {e}"
            )
            raise StrategyExecutionError(
                f"Invalid data provided for payload type '{payload_type_key}'. "
                f"Validation errors: {e}"
            ) from e
        except TypeError as e: # Catch potential issues if data isn't a dict
             logger.error(f"TypeError during payload construction for '{payload_type_key}': {e}")
             raise StrategyExecutionError(f"Incorrect data structure for '{payload_type_key}': {e}") from e

    def build(self, context: ResponseContext) -> InternalResponse:
        """
        Constructs the `InternalResponse` (either `InternalSuccessResponse` or
        `InternalErrorResponse`) based on the context's status.

        Args:
            context: The `ResponseContext` DTO.

        Returns:
            An `InternalResponse` instance.

        Raises:
            StrategyExecutionError: If building the payload or error details fails.
        """
        if context.status_is_success:
            try:
                # Build the strongly-typed payload
                payload = self._build_payload_from_context(context)
                # Use the factory to create the success envelope
                return self._factory.create_success(payload=payload, metadata=context.metadata)
            except StrategyExecutionError:
                 raise # Propagate validation errors
            except Exception as e:
                 logger.exception("Unexpected error during success payload construction.")
                 raise StrategyExecutionError(f"Failed to build success payload: {e}") from e
        else:
            # Build the ErrorDetails model from the raw dictionary
            try:
                if not context.internal_error_details:
                     logger.warning("Error status set but internal_error_details is empty. Creating minimal error.")
                     # Provide a minimal valid ErrorDetails if none was given
                     error_details_data = {"code": "UNKNOWN_ERROR", "message": context.message or "Unknown error"}
                else:
                    error_details_data = context.internal_error_details

                # --- Pydantic Validation ---
                error_details = ErrorDetails(**error_details_data)
                logger.debug("Successfully built ErrorDetails.")
                # Use the factory to create the error envelope
                return self._factory.create_error(error_details=error_details, metadata=context.metadata)
            except ValidationError as e:
                logger.critical(
                    f"FATAL: Pydantic validation failed for internal_error_details: {e}. "
                    f"Original details: {context.internal_error_details}. "
                    "Falling back to a failsafe error response."
                )
                # --- Failsafe Error ---
                # If the provided error details are fundamentally invalid,
                # create a generic error pointing out the build failure.
                failsafe_error = ErrorDetails(
                    error_type=e.__class__.__name__,
                    code="INTERNAL_ERROR_BUILD_FAILURE",
                    message="Server failed to construct the original error response.",
                    details={
                        "original_error_details": str(context.internal_error_details),
                        "validation_error": e.errors()
                        },
                    severity="CRITICAL"
                )
                # Still use the factory to ensure a valid envelope
                return self._factory.create_error(error_details=failsafe_error, metadata=context.metadata)
            except TypeError as e: # Catch issues if error_details isn't a dict
                 logger.error(f"TypeError during ErrorDetails construction: {e}")
                 raise StrategyExecutionError(f"Incorrect data structure for internal_error_details: {e}") from e


class ExistingInternalBuildStrategy(IInternalBuildStrategy):
    """
    A strategy that bypasses new construction and simply returns a pre-existing
    `InternalResponse` object (e.g., retrieved from a cache).

    This directly replaces the functionality of the old builder's
    `with_existing_internal_response` method in a cleaner, strategy-based way.
    """

    def __init__(self, existing_response: InternalResponse):
        """
        Initializes the strategy with the pre-built response.

        Args:
            existing_response: The fully-formed, Pydantic-native
                               `InternalResponse` instance to be returned.

        Raises:
            TypeError: If `existing_response` is not an instance of the expected
                       Pydantic union type (InternalSuccessResponse or InternalErrorResponse).
        """
        # Validate that the provided object matches our new Pydantic models
        if not isinstance(existing_response, (InternalSuccessResponse, InternalErrorResponse)):
            raise TypeError(
                "existing_response must be an instance of InternalSuccessResponse or InternalErrorResponse. "
                f"Got: {type(existing_response)}"
            )
        self._existing_response = existing_response
        logger.debug("ExistingInternalBuildStrategy initialized.")

    def build(self, context: ResponseContext) -> InternalResponse:
        """
        Returns the pre-configured `InternalResponse` instance.

        This implementation currently ignores the `ResponseContext`. It could
        be extended to potentially merge or override fields (like `message` or
        `metadata`) from the context into the existing response if needed, but
        the primary use case is returning the cached object as-is.

        Args:
            context: The `ResponseContext` DTO (ignored in this implementation).

        Returns:
            The pre-existing `InternalResponse` instance.
        """
        logger.debug("ExistingInternalBuildStrategy returning pre-built response.")
        # Potential extension: Merge context.message or metadata if required
        # For example:
        # if context.message:
        #     # Need a way to update the immutable response, maybe via model_copy
        #     updated_response = self._existing_response.model_copy(update={"message": context.message})
        #     return updated_response
        return self._existing_response


# --- B. Client Build Strategies ---

class IClientBuildStrategy(ABC):
    """
    Abstract Base Class (Interface) for all client view build strategies.
    Defines the contract for creating a `ClientResponseUnion` (our Pydantic model)
    based on the `ResponseContext` and the already-built `InternalResponse`.
    """

    @abstractmethod
    def build(
        self,
        context: ResponseContext,
        internal_response: InternalResponse
    ) -> ClientResponseUnion:
        """
        Builds and returns a `ClientResponseUnion` based on the context and
        the result of the internal build step.

        Args:
            context: The immutable DTO containing original configuration and shared data.
            internal_response: The `InternalResponse` (Success or Error) produced by the
                               `IInternalBuildStrategy`. This is the primary input for
                               translation by adapters.

        Returns:
            An instance of `ClientSuccessResponse` or `ClientErrorResponse`.

        Raises:
            StrategyExecutionError: If the strategy fails during execution.
        """
        pass


class AdapterClientBuildStrategy(IClientBuildStrategy):
    """
    The primary and recommended strategy for building the client view. It delegates
    the complex task of translating the `InternalResponse` into a client-safe
    `ClientResponseUnion` to an injected `ResponseAdapter`.

    This enforces a clean separation between the pipeline orchestration and the
    domain-specific translation logic. It also eliminates the need for manual
    client section building logic within the pipeline itself.
    """

    def __init__(
        self,
        adapter: ResponseAdapter,
        client_factory: ClientResponseFactory
    ):
        """
        Injects the core dependencies: the `ResponseAdapter` for translation logic
        and the `ClientResponseFactory` for creating the final envelope.

        Args:
            adapter: A concrete implementation of the `ResponseAdapter` interface.
            client_factory: The `ClientResponseFactory` instance.

        Raises:
            TypeError: If injected dependencies are not of the expected types.
        """
        if not isinstance(adapter, ResponseAdapter):
             # Check if it adheres to the ABC
             raise TypeError("adapter must be an instance implementing ResponseAdapter")
        if not isinstance(client_factory, ClientResponseFactory):
            raise TypeError("client_factory must be an instance of ClientResponseFactory")
        self._adapter = adapter
        self._client_factory = client_factory
        logger.debug("AdapterClientBuildStrategy initialized.")

    def build(
        self,
        context: ResponseContext,
        internal_response: InternalResponse
    ) -> ClientResponseUnion:
        """
        Orchestrates the translation using the `ResponseAdapter` and constructs
        the final `ClientResponseUnion` using the `ClientResponseFactory`.

        Args:
            context: The `ResponseContext` DTO.
            internal_response: The result from the internal build strategy.

        Returns:
            A `ClientResponseUnion` instance.

        Raises:
            StrategyExecutionError: If the adapter fails during translation and
                                    the fallback mechanism also fails.
        """
        # Extract common data needed for both success and error client responses
        action_name = context.metadata.get("action_name", "unknown_action")
        try:
             # Ensure metadata is a valid dict for ResponseMetadata
             metadata_dict = context.metadata if isinstance(context.metadata, dict) else {}
             response_metadata = ResponseMetadata(**metadata_dict)
        except ValidationError as e:
             logger.warning(f"Invalid metadata in ResponseContext: {e}. Using default metadata.")
             response_metadata = ResponseMetadata() # Use default empty metadata


        try:
            if internal_response.is_success:
                # --- Success Path ---
                logger.debug("AdapterClientBuildStrategy: Handling success response.")
                # 1. Delegate payload translation to the adapter
                display_list = self._adapter.translate_payload_to_display(
                    internal_response.payload
                )
                # 2. Use the client factory to create the success envelope
                return self._client_factory.create_success(
                    action_name=action_name,
                    message=context.message,
                    metadata=response_metadata,
                    display=display_list
                )
            else:
                # --- Error Path ---
                logger.debug("AdapterClientBuildStrategy: Handling error response.")
                # 1. Delegate internal error translation to the adapter
                client_error = self._adapter.translate_error_to_client_error(
                    internal_response.error
                )
                # 2. Use the client factory to create the error envelope
                return self._client_factory.create_error(
                    action_name=action_name,
                    metadata=response_metadata,
                    error=client_error
                )
        except Exception as e:
            # --- Failsafe for Translation Errors ---
            logger.exception(
                f"ResponseAdapter failed during translation for action '{action_name}'. "
                f"Internal response was success={internal_response.is_success}. Error: {e}"
            )
            try:
                # 1. Use the adapter's dedicated exception handler
                fallback_error = self._adapter.translate_exception(e, context)
                # 2. Use the client factory to create a guaranteed error response
                return self._client_factory.create_error(
                    action_name=action_name,
                    metadata=response_metadata,
                    error=fallback_error
                )
            except Exception as fallback_e:
                # --- Ultimate Failsafe ---
                # If the adapter's exception handler *also* fails, create
                # a hardcoded, minimal error response. This should be rare.
                logger.critical(
                    f"FATAL: ResponseAdapter's translate_exception failed: {fallback_e}. "
                    "Returning hardcoded failsafe error response."
                )
                failsafe_client_error = GenericClientError(
                     correlation_id=context.metadata.get("correlation_id", "UNKNOWN"),
                     message="A critical error occurred while generating the response.",
                     code="E-PIPELINE-CRITICAL",
                     severity="ERROR"
                )
                # We can still use the factory for consistency
                return self._client_factory.create_error(
                     action_name=action_name,
                     metadata=response_metadata,
                     error=failsafe_client_error
                )


# --------------------------------------------------------------------------
# Component 4: ResponsePipeline (The "Orchestrator")
# --------------------------------------------------------------------------

class ResponsePipeline:
    """
    The main orchestrator for building a `MixResponse`. It replaces the old
    `MixResponseBuilder` class and its complex `build()` method.

    It operates by composing an `IInternalBuildStrategy` and an
    `IClientBuildStrategy` and executing them sequentially using a
    `ResponseContext` DTO. This design is declarative, stateless, and promotes
    testability and extensibility.
    """

    def __init__(
        self,
        internal_strategy: IInternalBuildStrategy,
        client_strategy: IClientBuildStrategy
    ):
        """
        Initializes the pipeline by composing it with specific build strategies.

        Args:
            internal_strategy: An instance implementing `IInternalBuildStrategy`
                               that defines how the `InternalResponse` will be built.
            client_strategy: An instance implementing `IClientBuildStrategy`
                             that defines how the `ClientResponseUnion` will be built,
                             typically by translating the internal response.

        Raises:
            TypeError: If the provided strategies do not adhere to their interfaces.
        """
        if not isinstance(internal_strategy, IInternalBuildStrategy):
             raise TypeError("internal_strategy must implement IInternalBuildStrategy")
        if not isinstance(client_strategy, IClientBuildStrategy):
             raise TypeError("client_strategy must implement IClientBuildStrategy")

        self._internal_strategy = internal_strategy
        self._client_strategy = client_strategy
        logger.info("ResponsePipeline initialized.")

    def execute(self, context: ResponseContext) -> MixResponse:
        """
        Runs the full, end-to-end response generation process.

        Workflow:
        1. Executes the injected `IInternalBuildStrategy` using the context.
        2. Executes the injected `IClientBuildStrategy` using the context and the
           result from step 1.
        3. Combines the internal and client responses into a final `MixResponse`,
           triggering Pydantic validation via the `MixResponse` constructor.

        Args:
            context: The immutable `ResponseContext` DTO containing all necessary
                     input data, typically created by `ResponseContextBuilder`.

        Returns:
            The final, validated `MixResponse` Pydantic model.

        Raises:
            ResponsePipelineError: If context is invalid, a strategy fails, or the
                                   final MixResponse construction fails validation.
            MixResponseValidationError: If the final combination of internal and client
                                        responses fails MixResponse Pydantic validation
                                        (propagated from MixResponse constructor).
        """
        logger.debug(f"ResponsePipeline executing for context: {context}")
        if not isinstance(context, ResponseContext):
             raise TypeError("execute() requires a valid ResponseContext instance.")

        try:
            # --- Step 1: Build Internal Response ---
            logger.debug("Executing internal build strategy...")
            internal_response = self._internal_strategy.build(context)
            logger.debug(f"Internal build strategy completed. Result: {type(internal_response)}")

            # --- Step 2: Build Client Response ---
            logger.debug("Executing client build strategy...")
            client_response = self._client_strategy.build(
                context, internal_response
            )
            logger.debug(f"Client build strategy completed. Result: {type(client_response)}")

            # --- Step 3: Combine & Validate Final Wrapper ---
            logger.debug("Combining internal and client responses into MixResponse...")
            # The MixResponse constructor itself performs the final validation
            # and may raise MixResponseValidationError
            final_response = MixResponse(
                internal_response=internal_response,
                client_response=client_response
            )
            logger.info(f"ResponsePipeline execution successful. Final MixResponse created: {final_response!r}")
            return final_response

        except (StrategyExecutionError, ContextValidationError, MixResponseValidationError) as e:
            # Re-raise specific pipeline/validation errors directly
            logger.error(f"Pipeline execution failed due to known error: {e}")
            raise
        except Exception as e:
            # Catch any other unexpected exceptions during the pipeline
            logger.critical(
                f"Unhandled exception during ResponsePipeline execution: {e}",
                exc_info=True # Log stack trace for critical errors
            )
            # Wrap unexpected errors in our custom exception type
            raise ResponsePipelineError(
                f"Unexpected pipeline execution failure: {e}"
            ) from e

