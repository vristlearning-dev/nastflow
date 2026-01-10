"""
Production-ready and Extensible Registry Framework
=================================================
This module provides a powerful, extensible, thread-safe registry framework.

Components
----------
1.  **CacheManager**: A simple, internal key-value cache.
2.  **RegistryItem**: A standard container for stored items.
3.  **Factory Utilities**: Helper functions (`is_valid_factory`, `assert_valid_factory`)
    and a `PydanticFactoryType` protocol for validating factory callables.
4.  **BaseRegistryManager**: A generic, thread-safe, key-value registry with
    default error policies and lifecycle methods.
5.  **RegistryManagerF**: An abstract subclass of `BaseRegistryManager` that
    provides the generic logic for all lazy-loading, factory-based registries.
"""

import inspect
import threading
import logging
from dataclasses import dataclass, field
from typing import (Any, Callable, Protocol, runtime_checkable,
                    Generic, Type, Dict, List, Optional, TypedDict,
                    TypeVar, overload, Union, Literal)
from abc import ABC, abstractmethod
from pydantic import BaseModel

# Add V3 exception imports
from ...exc import exc as app_exc
from ...exc import exc_enum as enums

keyType = TypeVar("keyType")  # key type of the registry symbol or name
ItemType = TypeVar("ItemType")  # value type stored in the registry

# =============================================================
# Simple Cache Manager
# =============================================================


class CacheManager(Generic[keyType, ItemType]):
    """
    A lightweight, thread-safe, in-memory cache for internal registry use.

    This class provides a simple dictionary-based cache with a lock to ensure
    that all operations (get, set, invalidate) are safe in concurrent contexts.
    It is a core component of the BaseRegistryManager but is not intended for
    direct public use.
    """

    def __init__(self):
        """Initializes the CacheManager with a private cache and a re-entrant lock."""
        self._cache: Dict[keyType, ItemType] = {}
        self._lock = threading.RLock()

    def get(self, name: keyType) -> Optional[ItemType]:
        """
        Retrieve a cached item by key in a thread-safe manner.

        Parameters
        ----------
        name : keyType
            The key of the item to retrieve.

        Returns
        -------
        Optional[ItemType]
            The cached item, or None if the key is not found.
        """
        with self._lock:
            return self._cache.get(name)

    def set(self, name: keyType, value: ItemType):
        """
        Store an item in the cache in a thread-safe manner.

        Parameters
        ----------
        name : keyType
            The key to associate with the item.
        value : ItemType
            The item to store.
        """
        with self._lock:
            self._cache[name] = value

    def invalidate(self, name: keyType):
        """
        Remove an item from the cache if it exists, in a thread-safe manner.

        Parameters
        ----------
        name : keyType
            The key of the item to remove.
        """
        with self._lock:
            if name in self._cache:
                del self._cache[name]

# =============================================================
# RegistryItem TypedDict
# =============================================================


class RegistryItem(TypedDict, Generic[ItemType]):
    """Standard storage container for registry entries."""
    item: ItemType
    cached: Optional[Any]

# =============================================================
# Factory Validation Utilities & Protocol
# =============================================================

# Utility functions for validating factory callables
# WARNING: Obsolete, since the whole factory storing mechanism is chanted to use FactoryEntry

def is_valid_factory(factory, *, return_type=None, protocol_type=None) -> bool:
    """Validate whether a factory function satisfies structural and type requirements."""
    if not callable(factory):
        return False
    if protocol_type is not None and not isinstance(factory, protocol_type):
        return False
    if return_type is not None:
        sig = inspect.signature(factory)
        ret = sig.return_annotation
        if ret is not inspect.Signature.empty and ret is not Any and ret != return_type:
            return False
    return True

# Utility functions for validating factory callables
# WARNING: Obsolete, since the is_valid_factory function is obsolete
def assert_valid_factory(factory, *, return_type=None, protocol_type=None) -> None:
    """Assert that a factory satisfies required type constraints, raising app_exc.RegistryError if not."""
    if not is_valid_factory(factory, return_type=return_type, protocol_type=protocol_type):
        raise app_exc.RegistryError.create(
            code=enums.RegistryCode.FACTORY_INVALID,
            message=f"Factory '{factory.__name__}' does not conform to required signature.",
            details={
                "factory_name": factory.__name__,
                "expected_return_type": str(return_type),
                "expected_protocol_type": str(protocol_type)
            }
        )


def get_factory_return_type(factory: Callable) -> Type:
    """
    Retrieve the annotated return type of a factory callable.

    Parameters
    ----------
    factory : Callable
        The factory function to inspect.

    Returns
    -------
    Type
        The annotated return type of the factory.

    Raises
    ------
    app_exc.RegistryError.create(code=enums.RegistryCode.FACTORY_INVALID)
        If the factory is not callable or has no return annotation.
    """
    if not callable(factory):
        raise app_exc.RegistryError.create(
            code=enums.RegistryCode.FACTORY_INVALID,
            message="Provided factory is not a callable.",
            details={"factory_name": str(factory)}
        )

    sig = inspect.signature(factory)
    ret_type = sig.return_annotation

    if ret_type is inspect.Signature.empty or ret_type is Any:
        raise app_exc.RegistryError.create(
            code=enums.RegistryCode.FACTORY_INVALID,
            message=f"Factory '{factory.__name__}' must have an explicit return type annotation.",
            details={"factory_name": factory.__name__}
        )

    return ret_type


class TypeMismatchError(TypeError):
    """Custom exception for type mismatches in factory validation."""
    pass

def assert_factory_returns(factory: Callable, expected_type: Type) -> None:
    """
    Asserts at runtime that a factory's return type annotation is a
    subclass of the expected type.

    Parameters
    ----------
    factory : Callable
        The factory function to validate.
    expected_type : Type
        The base type that the factory's return annotation should be a
        subclass of (e.g., `pydantic.BaseModel`).

    Raises
    ------
    app_exc.RegistryError.create(code=enums.RegistryCode.FACTORY_RETURN_TYPE_MISMATCH)
        If the factory's annotated return type is not a subclass of `expected_type`.
    """
    ret_type = get_factory_return_type(factory)

    if ret_type is None:

        msg = f"Factory '{getattr(factory, '__name__', str(factory))}' has no resolvable return annotation. "
        msg += f"Expected a return type that is a subclass of '{expected_type.__name__}'. "
        msg += "Add an explicit return annotation or resolve any forward refs."

        
        raise app_exc.RegistryError.create(
            code=enums.RegistryCode.FACTORY_RETURN_TYPE_MISMATCH,
            message = msg,
            details={
                "factory": str(factory),
                "error_details": (
                    "A return type hint is required for factories registered with a PydanticRegistryManager. "
                    "This ensures that the registry can validate the output type."
                ),
                "suggestion": (
                    "Ensure the factory has a valid return type hint (e.g., '-> MyPydanticModel:'). "
                    "If this factory does not produce a Pydantic model, consider registering it with a "
                    "more generic manager like 'BaseRegistryManager'."
                )
            }
        )

    # The core check: is the annotated return type a subclass of what we expect?
    if not issubclass(ret_type, expected_type):
        raise app_exc.RegistryError.create(
            code=enums.RegistryCode.FACTORY_RETURN_TYPE_MISMATCH,
            message=f"Factory '{factory.__name__}' is annotated to return '{ret_type.__name__}', which is not a subclass of '{expected_type.__name__}'.",
            details={
                "factory_name": factory.__name__,
                "annotated_return_type": ret_type.__name__,
                "expected_type": expected_type.__name__
            }
        )


@runtime_checkable
class PydanticFactoryType(Protocol):
    """Protocol for Pydantic factory callables."""
    def __call__(self, payload: Any) -> BaseModel: ...

# =============================================================
# BaseRegistryManager - Simple Key-Value Registry
# =============================================================


class BaseRegistryManager(Generic[keyType, ItemType]):
    """
    A generic, thread-safe, key-value registry with caching hooks.

    Provides a complete lifecycle for registering, retrieving, and managing
    pre-constructed items. Subclasses can override error and caching methods
    for specialized behavior.

    Examples
    --------
    >>> class SimpleStringRegistry(BaseRegistryManager[str, str]):
    ...     pass
    >>>
    >>> registry = SimpleStringRegistry()
    >>> registry.register("greeting", "Hello, World!")
    >>> print(registry.get("greeting"))
    Hello, World!
    """

    def __init__(self):
        """
        Initialize the registry instance.

        Creates a dedicated lock, a private cache manager, and the internal
        storage dictionary. Each instance manages its own lifecycle to avoid
        shared global state.
        """
        self._lock = threading.Lock()
        self._cache_manager = CacheManager[keyType, ItemType]()
        self._registry: Dict[keyType, RegistryItem[ItemType]] = {}
        self._logger = logging.getLogger(
            __name__).getChild(self.__class__.__name__)

    # --- Error Methods with Default Implementation ---
    def raise_already_exist(self, name: keyType) -> None:
        """
        Raise when attempting to register a duplicate entry.

        The default implementation raises a generic `KeyError`. Subclasses
        SHOULD override this to raise a more specific, domain-level exception.
        """
        raise app_exc.RegistryError.create(
            code=enums.RegistryCode.ITEM_ALREADY_EXISTS,
            message=f"Item '{name}' is already registered.",
            details={
                "item_name": str(name),
                "registry_name": self.__class__.__name__
            }
        )

    def raise_item_not_found(self, name: keyType) -> None:
        """
        Raise when attempting to retrieve or remove a missing entry.

        The default implementation raises a generic `KeyError`. Subclasses
        SHOULD override this to raise a more specific, domain-level exception.
        """
        raise app_exc.RegistryError.create(
            code=enums.RegistryCode.ITEM_NOT_FOUND,
            message=f"Item '{name}' not found in registry {self.__class__.__name__}",
            details={
                "item_name": str(name),
                "registry_name": self.__class__.__name__
            }
        )

    # --- Protected Storage Hooks ---
    def _set_record(self, name: keyType, value: ItemType) -> None:
        """
        Insert or overwrite a registry entry in the internal store.

        This protected method is the core mechanism for writing to the
        `_registry` dictionary. It standardizes the storage format using
        `RegistryItem` and ensures the cache is invalidated.

        Parameters
        ----------
        name : keyType
            The key for the registry entry.
        value : ItemType
            The raw value to store (e.g., a pre-built object or a `FactoryEntry`).
        """
        self._registry[name] = RegistryItem(item=value, cached=None)
        self._cache_manager.invalidate(name)

    def _get_record(self, name: keyType) -> RegistryItem[ItemType]:
        """
        Retrieve the underlying RegistryItem container from storage.

        Note
        ----
        This hook does not perform existence checks; callers are responsible
        for ensuring the key exists before calling this method.
        """
        return self._registry[name]

    def _delete_record(self, name: keyType) -> None:
        """
        Remove an entry from the internal storage dictionary.
        This is called by the public `unregister` method under a lock.
        """
        del self._registry[name]

    def _resolve_item(self, name: keyType, item: ItemType, *, build: bool = True) -> Any:
        """
        Resolves, builds, or transforms the raw stored item into its final state.

        This is a key extension point for subclasses. The default implementation
        simply returns the item as-is, which is the correct behavior for
        simple key-value registries.

        Parameters
        ----------
        name : keyType
            The key of the item being resolved.
        item : ItemType
            The raw item retrieved from storage.
        build : bool, optional
            A flag passed from the `get` method, indicating if a build/resolution
            is requested. This base implementation ignores it. Defaults to True.

        Returns
        -------
        Any
            The resolved, final item ready to be returned to the user.
        """
        return item



    # --- Caching Hook ---
    def should_cache(self, name: keyType, value: ItemType) -> bool:
        """
        Determine whether a resolved value should be cached.

        Subclasses override this method to define their caching strategy.
        The default behavior is `False` (no caching), which is a safe default.

        Parameters
        ----------
        name : keyType
            The key of the item being retrieved.
        value : ItemType
            The raw stored value (e.g., a `FactoryEntry` or a pre-built object).

        Returns
        -------
        bool
            `True` if the resolved/built item should be cached, `False` otherwise.
        """
        return False

    # --- Public API ---
    def register(self, name: keyType, item: ItemType, *, replace: bool = False) -> None:
        """
        Register a new pre-constructed item in the registry.

        Parameters
        ----------
        name : keyType
            The unique key for the registry entry.
        item : ItemType
            The item to store.
        replace : bool, optional
            If True, an existing item with the same name will be overwritten.
            Defaults to False.

        Raises
        ------
        Exception
            A domain-specific exception (as defined by `raise_already_exist`)
            if the name is already registered and `replace` is False.
        """


        """
        Register a new pre-constructed item in the registry.
        BaseRegistryManager.get(name):
            1. Acquire lock
            2. Ensure name exists
            3. Ask CacheManager if cached exists
            4. If yes → return cached
            5. Else → fetch item from storage
            6. Ask child registry if item should be cached
            7. If yes → cache it
            8. Return item

        """
        
        with self._lock:
            self._register(name, item, replace=replace)

    def _register(self, name: keyType, item: ItemType, *, replace: bool = False) -> None:
        """Protected registration hook with core logic."""
        if name in self._registry and not replace:
            self.raise_already_exist(name)
        self._set_record(name, item)
        self._logger.info(f"Registered component '{name}'.")

    def get(self, name: keyType, *, force_refresh: bool = False) -> ItemType:
        """
        Retrieve an item, applying the configured caching policy.

        Parameters
        ----------
        name : keyType
            The key of the item to retrieve.
        force_refresh : bool, optional
            If True, any existing cached value for this item will be
            invalidated before retrieval. Defaults to False.

        Returns
        -------
        ItemType
            The stored item.
        """
        with self._lock:
            return self._get(name, force_refresh=force_refresh)

    def _get(self, name: keyType, *, force_refresh: bool = False, build: bool = True) -> Any:
        """
        Protected retrieval hook that implements the full get/build/cache algorithm.

        This method acts as a "Template Method," defining the skeleton of the
        retrieval process while deferring specific steps (like resolution)
        to subclasses via the `_resolve_item` and `should_cache` hooks.
        """
        # Step 1: Ensure the item is registered before proceeding.
        # This check is safe because the public `get` method holds the lock.
        if name not in self._registry:
            self.raise_item_not_found(name)

        # Step 2: If a refresh is forced, clear the item from the cache.
        if force_refresh:
            self._cache_manager.invalidate(name)

        # Step 3: Attempt to retrieve from cache first for efficiency.
        cached = self._cache_manager.get(name)
        if cached is not None:
            self._logger.debug(f"Returning cached item '{name}'.")
            return cached
        
        self._logger.debug(f"No cache hit for '{name}'. Proceeding to resolve.")

        # Step 4: Get the raw stored item (e.g., an object or a FactoryEntry).
        raw_item = self._get_record(name)["item"]

        # Step 5: Resolve the raw item into its final form, passing the `build` flag.
        resolved_instance = self._resolve_item(name, raw_item, build=build)

        # Step 6: Apply the caching policy ONLY if the item was built.
        if build and self.should_cache(name, raw_item):
            self._logger.debug(f"Caching resolved instance for '{name}'.")
            self._cache_manager.set(name, resolved_instance)

        return resolved_instance

    def list_all(self) -> List[keyType]:
        """
        Return a list of all registered keys.

        Returns
        -------
        List[keyType]
            A list of all keys currently in the registry.
        """
        with self._lock:
            return list(self._registry.keys())

    def exists(self, name: keyType) -> bool:
        """
        Check if an item with the given name is registered.

        Parameters
        ----------
        name : keyType
            The key to check.

        Returns
        -------
        bool
            `True` if the key exists, `False` otherwise.
        """
        with self._lock:
            return name in self._registry

    def unregister(self, name: keyType) -> None:
        """
        Remove an item from the registry.

        If the item is not found, `raise_item_not_found` is invoked.

        Parameters
        ----------
        name : keyType
            The key of the item to remove.
        """
        with self._lock:
            if name not in self._registry:
                self.raise_item_not_found(name)
            self._delete_record(name)
            self._cache_manager.invalidate(name)
            self._logger.info(f"Unregistered component '{name}'.")

# =============================================================
# RegistryManagerF - Base for Factory-Based Registries
# =============================================================


# add FactoryEntry dataclass and type variable for generic
# factory return type
FactoryReturn = TypeVar("FactoryReturn")


@dataclass
class FactoryEntry(Generic[FactoryReturn]):
    """
    A DTO that encapsulates a factory function and all its arguments.

    This dataclass acts as a command object, holding all the information needed
    to construct another object at a later time. The `build` method executes
    the factory with its stored arguments.

    Attributes
    ----------
    factory : Callable[..., FactoryReturn]
        The factory function to be called.
    payload : Any, optional
        A primary payload, passed as the first positional argument to the factory.
    args : List[Any]
        Additional positional arguments for the factory.
    kwargs : Dict[str, Any]
        Additional keyword arguments for the factory.
    """
    factory: Callable[..., FactoryReturn]
    payload: Any = None
    args: List[Any] = field(default_factory=list)
    kwargs: Dict[str, Any] = field(default_factory=dict)

    def build(self) -> FactoryReturn:
        """
        Execute the factory with its stored arguments.

        Returns
        -------
        FactoryReturn
            The newly constructed object.
        """
        if self.payload is not None:
            return self.factory(self.payload, *self.args, **self.kwargs)
        return self.factory(*self.args, **self.kwargs)


FactoryItem = Union[ItemType, Callable[..., ItemType], FactoryEntry[ItemType]]
"""
FactoryItem represents either a callable that produces an ItemType or a FactoryEntry
that encapsulates a factory and its construction parameters. factory also produces an ItemType.
"""

# OPTIMIZE: Consider overriding the `_get_storage` and `_set_storage` methods to
# directly store FactoryEntry with more control and get them with build option.
# it will reduce the `overriding` concern to public `get` method if no other reason are 
# present.

class RegistryManagerF(BaseRegistryManager[keyType, FactoryEntry[ItemType]], ABC):
    """
    Abstract base class for lazy-loading, factory-based registries.

    Extends `BaseRegistryManager` by overriding the `_resolve_item` hook to
    implement the build logic for `FactoryEntry` DTOs.
    """

    def __init__(self, factory_validator: Optional[Callable] = None):
        """
        Initializes the factory-based registry manager.

        Parameters
        ----------
        factory_validator : Optional[Callable], optional
            An optional callable that will be used to validate any factory
            during registration. It should accept the factory as its argument.
        """
        super().__init__()
        self._factory_validator: Optional[Callable] = None
        if factory_validator is not None:
            self.set_factory_validator(factory_validator)

    def set_factory_validator(self, validator: Callable) -> None:
        """
        Set or replace the factory validator for this registry instance.

        Parameters
        ----------
        validator : Optional[Callable]
            A callable that accepts a factory function and raises an exception
            if the factory is invalid.
        """
        if validator is not None and not callable(validator):
            raise app_exc.RegistryError.create(
                code=enums.RegistryCode.VALIDATOR_INVALID,
                message="Validator must be a callable.",
                details={"validator_type": type(validator).__name__}
            )
        self._factory_validator = validator

    def register(
        self,
        name: keyType,
        item_or_factory: FactoryItem[ItemType],
        payload: Any = None,
        args: Optional[List[Any]] = None,
        kwargs: Optional[Dict[str, Any]] = None,
        *,
        replace: bool = False
    ) -> None:
        """
        Unified implementation compatible with the overloads:
        - if `item_or_factory` is a FactoryEntry -> use it
        - if callable -> build a FactoryEntry from args/payload
        - else -> treat as already-built ItemType and delegate to super().register
        """
        if isinstance(item_or_factory, FactoryEntry):
            factory_entry = item_or_factory
            
        elif callable(item_or_factory):
            factory_entry = FactoryEntry[ItemType](
                factory=item_or_factory,
                payload=payload,
                args=args or [],
                kwargs=kwargs or {}
            )
        else:
            # already-built item; delegate to base register
            super().register(name, item_or_factory)  # type: ignore[arg-type]
            return

        if replace:
            with self._lock:
                self._set_record(name, factory_entry)
                return

        super().register(name, factory_entry)


    def _resolve_item(self, name: keyType, item: FactoryEntry[ItemType], *, build=True) -> Union[ItemType, FactoryEntry[ItemType]]:
        """
        Overrides the base implementation to build the item from a FactoryEntry.

        This method is called by the `get` method in the `BaseRegistryManager`.

        Parameters
        ----------
        name : keyType
            The key of the item being resolved.
        item : FactoryEntry[ItemType]
            The `FactoryEntry` DTO retrieved from storage.

        Returns
        -------
        Union[ItemType, FactoryEntry[ItemType]]
            The final, constructed object or the raw FactoryEntry if build is False.
        """

        if not build:
            return item
        
        if not isinstance(item, FactoryEntry):
            raise app_exc.RegistryError.create(
                code=enums.RegistryCode.ITEM_NOT_BUILDABLE,
                message=f"Stored item for '{name}' is not a FactoryEntry and cannot be built.",
                details={
                    "item_name": str(name),
                    "stored_type": type(item).__name__
                }
            )

        if self._factory_validator is not None and callable(item.factory):
            self._factory_validator(item.factory)
        
        # The entire "build" logic is now encapsulated here.
        return item.build()

    @overload
    def get(self, name: keyType, *, force_refresh: bool = ...) -> FactoryEntry[ItemType]: ...

    @overload
    def get(self, name: keyType, *,
            build: Literal[True] = True, force_refresh: bool = False) -> ItemType: ...

    @overload
    def get(self, name: keyType, *,
            build: Literal[False], force_refresh: bool = False) -> FactoryEntry[ItemType]: ...

    def get(self, name: keyType, *, build: bool = True, force_refresh: bool = False
            ) -> Union[ItemType, FactoryEntry[ItemType]]:
        """
        Retrieve an item, building it from its factory by default.
        
        This method overrides the base `get` to implement lazy-loading. It
        retrieves the stored `FactoryEntry`, and by default, calls its
        `.build()` method to construct and return the final object.


        Parameters
        ----------
        name : keyType
            The key of the item to retrieve.
        build : bool, optional
            If True (default), constructs and returns the final item.
            If False, returns the raw `FactoryEntry` DTO without building it.
        force_refresh : bool, optional
            If True, bypasses the cache and forces a new build of the item.

        Returns
        -------
        Union[ItemType, FactoryEntry[ItemType]]
            The constructed item (`ItemType`) if `build` is True, or the raw
            `FactoryEntry` DTO if `build` is False.

        """
        with self._lock:

            # The parent `get` method retrieves the stored item, which in this
            # case is the FactoryEntry DTO. We pass force_refresh so that the
            # parent doesn't return a stale FactoryEntry DTO itself.

            item: Union[ItemType, FactoryEntry[ItemType]] = super()._get(name, force_refresh=force_refresh, build=build)

            return item
