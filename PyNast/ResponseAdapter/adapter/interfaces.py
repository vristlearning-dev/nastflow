from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from PyNast.ResponseAdapter.models import InternalPayload, InternalResponse
    from ..profiles.v3.profile_models import SectionConfig


class IAdapterInput(ABC):
    """
    Defines the "Consistent Contract" (Interface) that the adapter engine
    and its components (builders, resolvers) rely on.
    
    This interface acts as a façade over the complete request and configuration
    context, providing a stable and testable API for accessing data.
    """

    # --- V3 Methods for clean data access ---

    @abstractmethod
    def get_data_source(self, source_name: str) -> Any:
        """
        Retrieves a top-level data source object by its logical name.
        This is the primary method for V3 resolvers to get access to raw data.

        Example: `get_data_source("response")` -> returns the internal_response
        """
        pass

    @abstractmethod
    def get_config_value(self, config_path: str) -> Any:
        """
        Retrieves a value from the context's `SectionConfig` using a dot-notation path.
        This allows components to access their own configuration without needing the
        entire SectionConfig object.

        Example: `get_config_value("resolver.resolver_kwargs.timeout")` -> returns 30
        """
        pass

    # --- Legacy Methods (still required by older adapter components) ---

    @abstractmethod
    def is_error(self) -> bool:
        pass

    @abstractmethod
    def get_error_data(self) -> Dict[str, Any]:
        pass

    @property
    @abstractmethod
    def message(self) -> str:
        pass

    @property
    @abstractmethod
    def metadata(self) -> Dict[str, Any]:
        pass

    @property
    @abstractmethod
    def internal_payload(self) -> Optional[InternalPayload]:
        pass

    @property
    @abstractmethod
    def internal_response(self) -> Optional[InternalResponse]:
        pass

