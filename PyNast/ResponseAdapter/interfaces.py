"""
Module: PyNast.ResponseAdapter.interfaces
Role: Defines the core interfaces for the ResponseAdapter system.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, TYPE_CHECKING, TypeVar, Generic, Self

if TYPE_CHECKING:
    from PyNast.actions import Action
    from PyNast.actions.V2.results import HandlerResult
    from .models import InternalResponse, ClientResponse
    from .adapter.adapter import ProfileFetcher, DisplaySectionAssembler, MetadataEnricher, ErrorTranslator

# Define a TypeVar for flexibility in IResponseAdapterService
AdapterT = TypeVar('AdapterT', bound='IResponseAdapter')
ResponseAdapterServiceT = TypeVar('ResponseAdapterServiceT', bound='IResponseAdapterService', covariant=True)


class IResponseAdapter(ABC):
    """Defines the contract for the primary response transformation service.

    This interface provides a bridge between the action dispatching layer and
    the response generation pipeline. It offers two distinct pathways for
    transforming results into a client-facing, JSON-serializable dictionary:

    1. `process()`: For all expected, structured outcomes (success or known
       domain errors) that are pre-wrapped in an `IAdapterInput` proxy.
    2. `process_system_error()`: A safety net for raw, unexpected system
       exceptions that are caught by the dispatcher's final exception handler.

    The implementing class is responsible for orchestrating the full response
    generation pipeline.

    Attributes:
        No attributes are defined in the interface.

    Example:
        # Conceptual usage within a dispatcher.
        try:
            # Business logic executes, resulting in a structured response.
            internal_response = command.execute() # e.g., InternalSuccessResponse
            adapter_input = ResponseAdapterContext(internal_response)

            # The dispatcher calls the primary `process` method.
            payload = response_adapter.process(adapter_input)

        except Exception as e:
            # For any UNEXPECTED failure, the dispatcher calls the safety net.
            # It does NOT create an IAdapterInput here.
            payload = response_adapter.process_system_error(
                error=e,
                metadata=action.meta.model_dump()
            )

        # The resulting payload is sent to the client.
        await consumer.send_json(payload)
    """

    @abstractmethod
    def process(self, adapter_input: "IAdapterInput") -> Dict[str, Any]:
        """Processes a pre-structured input context into a client-facing dictionary.

        This is the primary entry point for all standard response transformations
        where the outcome (success or known error) has been successfully
        wrapped in an IAdapterInput proxy object by the caller.

        Args:
            adapter_input (IAdapterInput): A proxy object that encapsulates the
                entire state of the response, including result data or a
                structured domain error, and all associated metadata.

        Returns:
            Dict[str, Any]: A JSON-serializable dictionary representing the
                complete client response.
        """
        pass

    @abstractmethod
    def process_system_error(self, error: Exception, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Transforms an unexpected, raw system error into a generic error payload.

        This method serves as a critical safety net. It is called when the
        dispatcher catches a raw, unexpected `Exception` (e.g., `AttributeError`,
        database failure) that occurred before a structured `InternalErrorResponse`
        could be formed.

        Args:
            error (Exception): The unexpected system exception that was caught.
            metadata (Dict[str, Any]): Contextual information from the original
                request, used to include a 'correlation_id' in the final
                error payload for tracing and support.

        Returns:
            Dict[str, Any]: A JSON-serializable dictionary representing a
                generic "500-level" internal server error, ensuring sensitive
                system details are not leaked.
        """
        pass

    @abstractmethod
    def process_background_ack(self, handler_result: 'HandlerResult') -> Dict[str, Any]:
        """Generates a lightweight acknowledgment payload for a background task.

        This method is used for fire-and-forget operations and typically
        bypasses the main response rendering pipeline for efficiency.

        Args:
            handler_result ('HandlerResult'): The result from a handler that
                initiated a background task, expected to contain a `task_id`.

        Returns:
            Dict[str, Any]: A simple dictionary acknowledging the request.
        """
        pass


class IResponseAdapterService(ABC, Generic[AdapterT]):
    """Interface for a Response Adapter Service.

    This service is responsible for providing configured instances of
    IResponseAdapter and for orchestrating the entire response
    adaptation pipeline. It is generic, allowing implementers to specify
    the exact subtype of IResponseAdapter they manage.

    Example:
        A concrete implementation of this interface (`ResponseAdapterService`)
        manages and provides a configured `IResponseAdapter` instance.

        >>> # 1. Define placeholder dependencies and models for the example
        >>> class PlaceholderResponseAdapter(IResponseAdapter):
        ...     def __init__(self, *args): pass
        ...     def process_success(self, data): return {"status": "ok", "data": data}
        ...     def process_error(self, error): return {"status": "error", "message": str(error)}
        ...     def process_system_error(self, error): return {"status": "system_error", "message": "A system error occurred."}
        ...     def process_background_ack(self, result): return {"status": "ack", "task_id": result.task_id}
        ...
        >>> class ConcreteAdapterService(IResponseAdapterService[PlaceholderResponseAdapter]):
        ...     _instance: Optional["ConcreteAdapterService"] = None
        ...     _adapter: Optional[PlaceholderResponseAdapter] = None
        ...
        ...     @classmethod
        ...     def get_instance(cls) -> "ConcreteAdapterService":
        ...         if not cls._instance:
        ...             cls._instance = cls()
        ...         return cls._instance
        ...
        ...     def configure(self, profile_fetcher, section_assembler, metadata_enricher, error_translator):
        ...         self._adapter = PlaceholderResponseAdapter(
        ...             profile_fetcher, section_assembler, metadata_enricher, error_translator
        ...         )
        ...
        ...     def get_adapter(self) -> PlaceholderResponseAdapter:
        ...         if not self._adapter:
        ...             raise RuntimeError("Service not configured.")
        ...         return self._adapter
        ...
        ...     def adapt(self, internal_response: "InternalResponse") -> "ClientResponse":
        ...         if not self._adapter:
        ...             raise RuntimeError("Service not configured.")
        ...         # Simplified for example: real logic would be more complex
        ...         if internal_response.success:
        ...             payload = self._adapter.process_success(internal_response.data)
        ...         else:
        ...             payload = self._adapter.process_error(internal_response.error)
        ...         return ClientResponse(payload=payload)
        ...
        >>> # 2. Placeholder classes for components and responses
        >>> class PlaceholderProfileFetcher: pass
        >>> class PlaceholderDisplaySectionAssembler: pass
        >>> class PlaceholderMetadataEnricher: pass
        >>> class PlaceholderErrorTranslator: pass
        >>> class InternalResponse:
        ...     def __init__(self, data=None, error=None):
        ...         self.data = data
        ...         self.error = error
        ...         self.success = error is None
        ...
        >>> class ClientResponse:
        ...     def __init__(self, payload):
        ...         self.payload = payload
        ...
        >>> # 3. Usage Example
        >>> service = ConcreteAdapterService.get_instance()
        >>> service.configure(
        ...     PlaceholderProfileFetcher(),
        ...     PlaceholderDisplaySectionAssembler(),
        ...     PlaceholderMetadataEnricher(),
        ...     PlaceholderErrorTranslator()
        ... )
        >>>
        >>> # Adapt a successful response
        >>> success_internal_resp = InternalResponse(data={"user_id": 123})
        >>> client_resp = service.adapt(success_internal_resp)
        >>> print(client_resp.payload)
        {'status': 'ok', 'data': {'user_id': 123}}
        >>>
        >>> # Adapt an error response
        >>> error_internal_resp = InternalResponse(error=ValueError("Invalid input"))
        >>> client_resp_err = service.adapt(error_internal_resp)
        >>> print(client_resp_err.payload)
        {'status': 'error', 'message': 'Invalid input'}
    """

    @classmethod
    @abstractmethod
    def get_instance(cls) -> Self:
        """
        Gets the singleton instance of the service.

        Implementations should ensure that this method provides a thread-safe
        singleton instance of the concrete service class.

        Returns
        -------
        Self
            The singleton instance of the response adapter service,
            typed to the implementing class.
        """
        pass

    @abstractmethod
    def configure(
        self,
        profile_fetcher: "ProfileFetcher",
        section_assembler: "DisplaySectionAssembler",
        metadata_enricher: "MetadataEnricher",
        error_translator: "ErrorTranslator",
    ) -> None:
        """
        Configures the service with its direct dependencies.

        This method is typically called once at application startup
        (e.g., by the `AdapterConfig`) to fully wire up the internal
        `IResponseAdapter` instance.

        Parameters
        ----------
        profile_fetcher : ProfileFetcher
            Component responsible for fetching response profiles.
        section_assembler : DisplaySectionAssembler
            Component that assembles the list of display sections.
        metadata_enricher : MetadataEnricher
            Component that creates and enriches the final response metadata.
        error_translator : ErrorTranslator
            Component that translates internal errors into client-facing errors.
        """
        pass

    @abstractmethod
    def get_adapter(self) -> AdapterT:
        """
        Retrieves the configured IResponseAdapter instance managed by this service.

        Returns
        -------
        AdapterT
            The configured adapter instance, typed to the specific `IResponseAdapter`
            subtype declared by the implementing class.
        """
        pass

    @abstractmethod
    def adapt(self, internal_response: "InternalResponse") -> "ClientResponse":
        """
        Transforms an InternalResponse into a ClientResponse using the
        configured adapter pipeline.

        This is the primary public method for triggering the response
        adaptation process.

        Parameters
        ----------
        internal_response : InternalResponse
            The internal response object containing the data and metadata
            to be transformed.

        Returns
        -------
        ClientResponse
            A final, client-facing response object.
        """
        pass