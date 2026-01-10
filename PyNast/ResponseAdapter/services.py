# PyNast/ResponseAdapter/services.py

from __future__ import annotations
import threading
import logging
from typing import Optional, Any, Dict, List, overload

from PyNast.core.services.locator import ServiceLocator, Lifetime

# Import the declarative configuration and keys
# from .config2 import COMPONENT_MANIFEST
# from .config_keys import CoreServices, RegistryManagers

# Component Imports
from .adapter.adapter import ResponseAdapter, ProfileFetcher, DisplaySectionAssembler, MetadataEnricher, ErrorTranslator
# from .registries.v2.service import RegistryService
from .models import InternalResponse, ClientResponse
from .adapter.context import ResponseAdapterContext
from PyNast.core.services.exceptions import ServiceError
from PyNast.ResponseAdapter.interfaces import IResponseAdapterService

logger = logging.getLogger(__name__)

class ConfigurationError(ServiceError):
    """Raised when the service is not configured correctly or is re-configured."""
    pass


# =============================================================
# ResponseAdapterService - The Main Service Facade
# =============================================================
class ResponseAdapterService(IResponseAdapterService[ResponseAdapter]):
    """
    A thread-safe, singleton service providing a simplified facade for the
    ResponseAdapter pipeline.

    This service is the primary public entry point for the entire Response
    Adapter system. It hides the internal complexity of component wiring,
    profile fetching, and pipeline execution behind a single `adapt()` method.

    Its dependencies are injected by the `AdapterConfig` at application startup,
    and it should be accessed via its `get_instance()` class method to ensure
    singleton behavior.
    """
    _instance: Optional[ResponseAdapterService] = None
    _lock = threading.Lock()

    def __init__(self):
        """
        Initializes the service instance.

        This constructor enforces the singleton pattern by raising an error if an
        instance of the service already exists. The `get_instance()` class
        method should be used for access.
        """
        if ResponseAdapterService._instance is not None:
            raise RuntimeError("Use get_instance() to get the singleton instance of this service.")
        
        self._is_configured = False
        self._adapter: Optional[ResponseAdapter] = None # type: ignore[annotation-unchecked]
        self._profile_manager: Optional[ResponseProfileRegistryManager] = None # type: ignore[annotation-unchecked]

    @property
    def is_configured(self) -> bool:
        """
        Checks if the service has been configured.

        Returns
        -------
        bool
            True if the `configure` method has been successfully called,
            False otherwise.
        """
        return self._is_configured

    @classmethod
    def get_instance(cls) -> ResponseAdapterService:
        """
        Gets the singleton instance of the service.

        This method uses a thread-safe, double-check locking pattern to ensure
        that only one instance of the service is created and used throughout
        the application's lifecycle.

        Returns
        -------
        ResponseAdapterService
            The single, global instance of the service.
        """
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def configure(
        self,
        profile_fetcher: ProfileFetcher,
        section_assembler: DisplaySectionAssembler,
        metadata_enricher: MetadataEnricher,
        error_translator: ErrorTranslator,
    ):
        """
        Configures the service with its direct dependencies.

        This method is called by the `AdapterConfig` at startup and should
        not be called directly by the application. It instantiates the
        internal `ResponseAdapter` with the provided pipeline components.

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
        if self._is_configured:
            logger.warning("ResponseAdapterService is already configured. Ignoring call.")
            return

        self._adapter =  ResponseAdapter(
            profile_fetcher=profile_fetcher,
            section_assembler=section_assembler,
            metadata_enricher=metadata_enricher,
            error_translator=error_translator
        )
        self._is_configured = True
        logger.info("ResponseAdapterService configured successfully.")

    def get_adapter(self) -> ResponseAdapter:
        """
        Retrieves the configured ResponseAdapter instance.

        For the current architecture, this service manages a single, universal
        adapter instance. The `action_type` and `command` parameters are
        ignored but kept for interface compliance.

        Returns
        -------
        ResponseAdapter
            The configured adapter instance.

        Raises
        ------
        ConfigurationError
            If the service has not been configured before this method is called.
        """
        if not self._is_configured or self._adapter is None:
            raise ConfigurationError("ResponseAdapterService must be configured to get an adapter.")
        return self._adapter


    def adapt(self, internal_response: InternalResponse) -> ClientResponse:
        """
        Transforms an InternalResponse into a ClientResponse.

        This is the primary public method of the service. It orchestrates the
        entire response adaptation pipeline, transforming a backend-oriented
        data structure into a final, client-facing response.

        Parameters
        ----------
        internal_response : InternalResponse
            The internal response object containing the data and metadata
            to be transformed.

        Returns
        -------
        ClientResponse
            A final, client-facing response object, ready to be serialized
            and sent to the client.

        Raises
        ------
        ConfigurationError
            If the service has not been configured before this method is called.
        """
        if not self._is_configured or self._adapter is None:
            raise ConfigurationError("ResponseAdapterService must be configured before calling 'adapt'.")

        # 1. Create the context proxy for this specific response
        adapter_input = ResponseAdapterContext(internal_response)

        # 2. Delegate the transformation to the configured adapter
        client_response = self._adapter.transform_to_client_view(adapter_input)

        # 3. Return the final client-facing response
        return client_response

