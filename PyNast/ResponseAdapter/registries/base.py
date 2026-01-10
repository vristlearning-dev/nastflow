import threading
from abc import ABC
import logging
from typing import (
    Any,
    Dict,
    List,
    Optional,
    Type,
    TypeVar,
    Callable,
    Generic,
    Tuple,
)

# V3 Exception System Imports
from ..exc import exc as app_exc
from ..exc import exc_enum as enums

# A TypeVar for the registry's key type (e.g., str, Tuple)
K = TypeVar('K')
# A TypeVar to represent any class that inherits from ABC
T = TypeVar('T')

# Set up a base logger for the module
logger = logging.getLogger(__name__)

class BaseRegistry(Generic[K, T], ABC):
    """
    Abstract base class for all registries.
    It provides a common interface for registration, retrieval, and introspection,
    and implements a thread-safe dictionary for concurrent access.
    """
    _registry: Dict[K, Type[T]] = {}
    _lock = threading.Lock()
    _logger = logging.getLogger(__name__).getChild('BaseRegistry')

    @classmethod
    def register(cls, name: K, component: Type[T]) -> None:
        """
        Registers a component under a given name.
        This operation is thread-safe and raises an exception if the name is already in use.
        """
        with cls._lock:
            if name in cls._registry:
                cls._logger.error(f"Attempted to register duplicate component: {name}")
                raise app_exc.RegistryError.create(
                    code=enums.RegistryCode.ITEM_ALREADY_EXISTS,
                    message=f"Component '{name}' is already registered in {cls.__name__}.",
                    details={
                        "component_name": str(name),
                        "registry_name": cls.__name__
                    }
                )
            cls._registry[name] = component
            cls._logger.info(f"Registered component '{name}' successfully.")

    @classmethod
    def get(cls, name: K) -> Type[T]:
        """
        Retrieves a registered component by name.
        This operation is thread-safe and raises an exception if the component is not found.
        """
        with cls._lock:
            if name not in cls._registry:
                cls._logger.error(f"Attempted to retrieve unregistered component: {name}")
                raise app_exc.RegistryError.create(
                    code=enums.RegistryCode.ITEM_NOT_FOUND,
                    message=f"Component '{name}' not found in {cls.__name__}.",
                    details={
                        "component_name": str(name),
                        "registry_name": cls.__name__
                    }
                )
            cls._logger.debug(f"Retrieved component '{name}'.")
            return cls._registry[name]

    @classmethod
    def list_all(cls) -> List[K]:
        """
        Returns a list of all currently registered component names.
        This method is thread-safe.
        """
        with cls._lock:
            return list(cls._registry.keys())

    @classmethod
    def exists(cls, name: K) -> bool:
        """
        Checks if a component with a given name exists in the registry.
        This method is thread-safe.
        """
        with cls._lock:
            return name in cls._registry

    @classmethod
    def unregister(cls, name: K) -> None:
        """
        Unregisters a component by name.
        This method is thread-safe and raises an exception if the component is not found.
        """
        with cls._lock:
            if name not in cls._registry:
                cls._logger.error(f"Attempted to unregister a non-existent component: {name}")
                raise app_exc.RegistryError.create(
                    code=enums.RegistryCode.ITEM_NOT_FOUND,
                    message=f"Cannot unregister. Component '{name}' not found in {cls.__name__}.",
                    details={
                        "component_name": str(name),
                        "registry_name": cls.__name__
                    }
                )
            del cls._registry[name]
            cls._logger.info(f"Unregistered component '{name}'.")
