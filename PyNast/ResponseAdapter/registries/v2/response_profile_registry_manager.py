"""
ResponseProfileRegistryManager and Context-Aware Accessor
=========================================================

This module provides the specialized, V3-integrated registry for managing
Response Profiles.

It extends the generic `RegistryManagerF` to provide domain-specific
error handling for a cleaner, more robust implementation.
"""

from __future__ import annotations
import contextvars
from typing import Any, Callable, Optional, List, Dict

# Use a forward reference for the ResponseProfile type to avoid circular imports
from typing import TYPE_CHECKING,TypeVar

from PyNast.ResponseAdapter.profiles.v3.profile_models import ResponseProfile

from .base_registry_manager import RegistryManagerF, FactoryItem, assert_factory_returns
from PyNast.ResponseAdapter.exc import exc as app_exc
from PyNast.ResponseAdapter.exc import exc_enum as enums


# ResponseProfileType = TypeVar("ResponseProfileType", bound="ResponseProfile")

# =============================================================
# ResponseProfileRegistryManager (Inherits from RegistryManagerF)
# =============================================================
class ResponseProfileRegistryManager(RegistryManagerF[str, ResponseProfile]):
    """
    A specialized registry for lazily-constructed ResponseProfile definitions.

    This class inherits its factory-based, lazy-loading, and caching logic
    from `RegistryManagerF`. Its primary role is to override the default error
    policies to use the application's V3 exception system, providing more
    structured and domain-specific errors for response profiles.
    """

    def __init__(self) -> None:
        """Initializes the ResponseProfileRegistryManager."""
        super().__init__(
            factory_validator=lambda factory: assert_factory_returns(factory, ResponseProfile) 
        )


    # ---------------------------------------------------------
    # Error Policies (Overriding BaseRegistryManager's defaults)
    # ---------------------------------------------------------
    def raise_already_exist(self, name: str) -> None:
        """Raise a V3-compliant error when a profile already exists."""
        raise app_exc.ProfileRegistryError.create(
            code=enums.ProfileRegistryCode.PROFILE_ALREADY_REGISTERED,
            details={"profile_name": name}
        )

    def raise_item_not_found(self, name: str) -> None:
        """Raise a V3-compliant error when a profile is not found."""
        raise app_exc.ProfileRegistryError.create(
            code=enums.ProfileRegistryCode.PROFILE_NOT_FOUND,
            details={"profile_name": name}
        )

    # ---------------------------------------------------------
    # Caching Policy
    # ---------------------------------------------------------
    def should_cache(self, name: str, value: Any) -> bool:
        """All response profiles are cached by default."""
        return True
    
    # ---------------------------------------------------------
    # Registration (Specialized for this registry)
    # ---------------------------------------------------------
    def register(
        self,
        name: str,
        item_or_factory: FactoryItem["ResponseProfile"],
        payload: Any = None,
        args: Optional[List[Any]] = None,
        kwargs: Optional[Dict[str, Any]] = None,
        *,
        replace: bool = False
    ) -> None:
        """
        Register a factory and its arguments for lazy construction of a ResponseProfile.
        """
        # This calls the `register` method on the parent `RegistryManagerF`,
        # which will correctly create the `FactoryEntry` DTO.
        super().register(
            name=name,
            item_or_factory=item_or_factory,
            payload=payload,
            args=args,
            kwargs=kwargs,
            replace=replace
        )


# =============================================================
# Context-Safe Global Wrapper
# =============================================================
_current_registry: contextvars.ContextVar[ResponseProfileRegistryManager] = contextvars.ContextVar(
    "current_response_profile_registry_manager"
)

_global_default_registry = ResponseProfileRegistryManager()


def set_registry_for_context(registry: ResponseProfileRegistryManager) -> contextvars.Token:
    """Assigns a specific registry manager instance to the current execution context."""
    return _current_registry.set(registry)


def get_registry() -> ResponseProfileRegistryManager:
    """
    Retrieves the active registry manager for the current execution context,
    falling back to the global default instance if no context is set.
    """
    return _current_registry.get(_global_default_registry)