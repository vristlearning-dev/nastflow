"""Module for the V2 implementation of the registry service.

This module provides a production-ready, unified delegation API for the
registry system. It defines the `RegistryService`, a facade that interacts
with different registry managers, abstracting the underlying storage and
management logic.
"""
from __future__ import annotations

import logging
from typing import TypeVar, Any, List, Optional
from PyNast.utils.converters import to_string_key

from .store import RegistryManagerStore, RegistryManagerProtocol


Key = TypeVar("Key")
Item = TypeVar("Item")


class RegistryService:
    """A unified facade for performing registry operations.

    This service acts as a single point of entry for all registry-related
    tasks. It delegates calls to the appropriate `RegistryManagerProtocol`
    instance stored in a `RegistryManagerStore`. The service itself is
    stateless and does not contain any domain-specific logic; it is a pure
    delegation layer.

    Attributes:
        _store (RegistryManagerStore): The underlying store for registry managers.
        _logger (logging.Logger): The logger for this service.

    Example:
        >>> from .store import RegistryManager
        >>>
        >>> # Create a simple registry manager
        >>> manager = RegistryManager()
        >>> manager.register("key1", "value1")
        >>>
        >>> # Create a store and register the manager
        >>> store = RegistryManagerStore()
        >>> store.add("my_registry", manager)
        >>>
        >>> # Initialize the service with the store
        >>> service = RegistryService(store=store)
        >>>
        >>> # Use the service to interact with the registry
        >>> item = service.get("my_registry", "key1")
        >>> print(item)
        value1
    """

    def __init__(self, store: Optional[RegistryManagerStore] = None):
        """Initializes the RegistryService.

        Args:
            store (Optional[RegistryManagerStore]): An optional registry manager
                store. If not provided, a new one will be created.
        """
        self._store = store or RegistryManagerStore()
        self._logger = logging.getLogger(__name__).getChild(self.__class__.__name__)

    # --- discovery ---
    def list_registries(self) -> List[str]:
        """Lists the names of all registered registry managers.

        Returns:
            List[str]: A list of names of the registered managers.
        """
        return self._store.list()

    def get_registry(self, registry_name: str) -> RegistryManagerProtocol:
        """Retrieves a registry manager instance by its name.

        Args:
            registry_name (str): The name of the registry manager to retrieve.

        Returns:
            RegistryManagerProtocol: The registry manager instance.
        """
        key = to_string_key(registry_name)
        return self._store.get(key)

    def get_manager(self, name: str) -> RegistryManagerProtocol:
        """An alias for get_registry to match alternative terminology.

        Args:
            name (str): The name of the registry manager to retrieve.

        Returns:
            RegistryManager: The registry manager instance.
        """
        return self.get_registry(name)

    def register_manager(self, name: str, manager: RegistryManagerProtocol) -> None:
        """Registers a new registry manager instance in the store.

        Args:
            name (str): The name to register the manager under.
            manager (RegistryManagerProtocol): The manager instance to register.
        """
        key = to_string_key(name)
        
        self._store[key] = manager
        self._logger.debug("Registered registry manager '%s'", name)

    # --- delegated item APIs ---
    def register(self, registry_name: str, name: Any, item: Any, *, replace: bool = False, **kwargs) -> None:
        """Delegates item registration to the specified registry manager.

        This method passes all arguments directly to the `register` method
        of the underlying registry manager.

        Args:
            registry_name (str): The name of the target registry.
            name (Any): The key or name of the item to register.
            item (Any): The item to register.
            replace (bool): Whether to replace an existing item with the same name.
            **kwargs: Additional keyword arguments to pass to the underlying
                manager, such as `payload`, `args` for factory-based registries.
        """
        registry = self.get_registry(registry_name)
        key = to_string_key(name)
        # Delegate directly — intentionally do not wrap errors in Phase 1.
        registry.register(key, item, replace=replace, **kwargs)
        self._logger.debug("Registered item '%s' in registry '%s'", key, registry_name)

    def get(self, registry_name: str, name: Any, **kwargs) -> Any:
        """Delegates item retrieval to the specified registry manager.

        This method passes all arguments directly to the `get` method of the
        underlying registry manager.

        Args:
            registry_name (str): The name of the target registry.
            name (Any): The key or name of the item to retrieve.
            **kwargs: Additional keyword arguments, such as `build` or
                `force_refresh` for factory-based registries.

        Returns:
            Any: The retrieved item.
        """
        registry = self.get_registry(registry_name)
        key = to_string_key(name)
        result = registry.get(key, **kwargs)
        self._logger.debug("Retrieved item '%s' from registry '%s'", key, registry_name)
        return result

    def exists(self, registry_name: str, name: Any) -> bool:
        """Checks if an item exists in the specified registry manager.

        Args:
            registry_name (str): The name of the target registry.
            name (Any): The key or name of the item to check.

        Returns:
            bool: True if the item exists, False otherwise.
        """
        registry = self.get_registry(registry_name)
        key = to_string_key(name)
        return registry.exists(key)

    def unregister(self, registry_name: str, name: Any) -> None:
        """Delegates item unregistration to the specified registry manager.

        Args:
            registry_name (str): The name of the target registry.
            name (Any): The key or name of the item to unregister.
        """
        registry = self.get_registry(registry_name)
        key = to_string_key(name)
        registry.unregister(key)
        self._logger.debug("Unregistered item '%s' from registry '%s'", key, registry_name)

    def list_all(self, registry_name: str) -> List[Any]:
        """Lists all items in the specified registry manager.

        Args:
            registry_name (str): The name of the target registry.

        Returns:
            List[Any]: A list of all items in the registry.
        """
        registry = self.get_registry(to_string_key(registry_name))
        return registry.list_all()