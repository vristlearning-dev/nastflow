"""
PydanticRegistryManager
=======================
This module provides a specialized registry for Pydantic models, extending
the factory-based `RegistryManagerF`.
"""

from typing import Any, Callable, List, Optional, TypeVar, Union, Dict
from pydantic import BaseModel

from .base_registry_manager import RegistryManagerF, assert_factory_returns, FactoryEntry, FactoryItem

# Add V3 exception imports
from ...exc import exc as app_exc
from ...exc import exc_enum as enums

PydanticModel = TypeVar("PydanticModel", bound=BaseModel)

PydanticFactoryItem = Union[PydanticModel, FactoryEntry[PydanticModel], Callable[..., PydanticModel]]

# =============================================================
# PydanticRegistryManager
# =============================================================
class PydanticRegistryManager(RegistryManagerF[str, PydanticModel]):
    """
    A specialized registry for Pydantic models that inherits from RegistryManagerF.

    It provides a concrete implementation with specialized error messages and
    a default caching policy suitable for lazily-constructed Pydantic models.
    """

    def __init__(self) -> None:
        """Initializes the PydanticRegistryManager."""
        super().__init__(
            factory_validator=lambda factory: assert_factory_returns(factory, BaseModel)
        )

    def raise_already_exist(self, name: str) -> None:
        """Raise a specific error when a Pydantic model already exists."""
        raise app_exc.RegistryError.create(
            code=enums.RegistryCode.ITEM_ALREADY_EXISTS,
            message=f"Pydantic Model '{name}' already exists in registry.",
            details={
                "item_name": name,
                "registry_name": self.__class__.__name__
            }
        )

    def raise_item_not_found(self, name: str) -> None:
        """Raise a specific error when a Pydantic model is not found."""
        raise app_exc.RegistryError.create(
            code=enums.RegistryCode.ITEM_NOT_FOUND,
            message=f"Pydantic Model '{name}' not found in registry.",
            details={
                "item_name": name,
                "registry_name": self.__class__.__name__
            }
        )

    def should_cache(self, name: str, value: Any) -> bool:
        """
        Caching policy for this registry. By default, all constructed
        Pydantic models are cached.
        """
        return True

    def register(
        self, 
        name: str, 
        item_or_factory: FactoryItem[PydanticModel], 
        payload: Any = None, 
        args: Optional[List[Any]] = None,
        kwargs: Optional[Dict[str, Any]] = None,
        *,
        replace: bool = False) -> None:
        """
        Register a Pydantic factory and payload under a specific name.

        This method adds a validation step to ensure the provided factory
        is suitable for creating Pydantic models before calling the
        parent `register` method.

        Args:
            name: The name of the model.
            factory: A callable that accepts a payload and returns a `BaseModel`.
            payload: The raw data to be passed to the factory during construction.
            replace: If True, allows overwriting an existing registration.
            kwargs: Additional arguments to be passed to the factory, via FactoryEntry.
        
        Raises:
            TypeError: If the factory does not conform to the expected signature.
        """
        
        # Delegate the actual registration logic to the parent factory-based manager
        super().register(name, item_or_factory, payload, args=args, kwargs=kwargs, replace=replace)