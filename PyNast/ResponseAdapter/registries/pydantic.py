"""
ResponseProfileRegistryManager and Context-Aware Accessor
=========================================================

This module provides the V3 implementation for managing response profiles.
It replaces the previous class-based registry with a more flexible,
instance-based, and context-aware manager.

Key Components:
- ResponseProfileRegistryManager: An instance-based, thread-safe manager
  that stores profile *definitions* (factory and payload) lazily. It
  handles caching and delegates all construction/validation to a factory.
- get_registry(): A context-aware getter that returns a registry instance
  specific to the current execution context (using `contextvars`), with a
  fallback to a global default instance. This is the primary way the
  application should access a registry.
"""

import threading
import contextvars
from typing import Any, Callable, Dict, Optional

from PyNast.ResponseAdapter.exc import exc as app_exc
from PyNast.ResponseAdapter.exc import exc_enum as enums

# Type alias for the factory signature.
# The factory receives a raw payload and returns a constructed ResponseProfile.
Factory = Callable[[Any], Any]

@runtime_checkable
class ResponseProfileFactoryType(Protocol):
    def __call__(self, payload: Any) -> ResponseProfile: ...



class ResponseProfileRegistryManager:
    """
    An instance-based, thread-safe registry for storing lazy profile definitions.

    Each registered profile stores:
        - factory: A callable that takes a payload and returns a ResponseProfile instance.
        - payload: The raw configuration object (e.g., a dictionary).
        - cached: The memoized ResponseProfile instance after first construction.

     Examples
    --------
    Basic usage with a factory:

        >>> def factory(payload):
        ...     return ResponseProfile(**payload)
        ...
        >>> reg = ResponseProfileRegistryManager()
        >>> reg.register(
        ...     name="PIPELINE_PROFILE",
        ...     factory=factory,
        ...     payload={"name": "PIPELINE_PROFILE", "client_sections": []},
        ... )
        >>> profile = reg.get("PIPELINE_PROFILE")
        >>> profile.name
        'PIPELINE_PROFILE'

    Context-aware usage:

        >>> ctx_reg = ResponseProfileRegistryManager()
        >>> set_registry_for_context(ctx_reg)
        >>> get_registry().register(
        ...     name="CTX_PROFILE",
        ...     factory=factory,
        ...     payload={"name": "CTX_PROFILE", "client_sections": []},
        ... )
        >>> get_registry().get("CTX_PROFILE").name
        'CTX_PROFILE'

    Notes:
        - This instance-based design improves testability and context isolation.
        - The manager's sole responsibility is storage and caching; it delegates
          all validation and construction to the injected factory.
        - It does not wrap factory errors; factories are expected to raise
          standardized domain exceptions (e.g., ProfileConfigError).
    """

    def __init__(self):
        self._store: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.RLock()

    def register(
        self,
        name: str,
        factory: Factory,
        payload: Any,
        *,
        cache: bool = True,
        replace: bool = False,
    ) -> None:
        """
        Register a profile definition for lazy construction.

        Args:
            name: The unique identifier for the profile.
            factory: A callable that receives the payload and returns a ResponseProfile.
            payload: The raw data for the profile, stored without validation.
            cache: If True, the constructed instance is memoized on first use.
            replace: If False (default), attempting to register a duplicate name raises an error.

        Raises:
            ProfileRegistryError: If the profile name is invalid or already exists and `replace=False`.
        """
        if not isinstance(name, str) or not name.strip():
            raise app_exc.ProfileRegistryError.create(
                code=enums.ProfileRegistryCode.PROFILE_NOT_FOUND, # Re-using for invalid name
                message=f"Profile name must be a non-empty string, but received: {name!r}"
            )

        with self._lock:
            if name in self._store and not replace:
                raise app_exc.ProfileRegistryError.create(
                    code=enums.ProfileRegistryCode.PROFILE_ALREADY_REGISTERED,
                    details={"profile_name": name}
                )

            self._store[name] = {
                "factory": factory,
                "payload": payload,
                "cached": None if cache else False,
            }

    def get(self, name: str, *, force_refresh: bool = False) -> Any:
        """
        Lazily construct and retrieve a ResponseProfile instance on-demand.

        On the first call for a given name, it invokes the associated factory
        with the stored payload and caches the result (if caching is enabled).
        Subsequent calls return the cached instance.

        Args:
            name: The name of the profile to retrieve.
            force_refresh: If True, bypasses the cache and forces a new construction
                           of the profile using the factory.

        Returns:
            The constructed and validated ResponseProfile instance.

        Raises:
            ProfileRegistryError: If the profile name is not found.
            ProfileConfigError: If the factory fails during construction or validation
                                (bubbled up from the factory).
        """
        with self._lock:
            if name not in self._store:
                raise app_exc.ProfileRegistryError.create(
                    code=enums.ProfileRegistryCode.PROFILE_NOT_FOUND,
                    details={"profile_name": name}
                )

            entry = self._store[name]
            factory = entry["factory"]
            payload = entry["payload"]
            cached = entry["cached"]

            # If caching is disabled or a refresh is forced, always build a new instance.
            if cached is False or force_refresh:
                return factory(payload)

            # If it's the first access (cache is None), build, cache, and return.
            if cached is None:
                instance = factory(payload)
                entry["cached"] = instance
                return instance

            # Otherwise, return the already cached instance.
            return cached

    def unregister(self, name: str) -> None:
        """
        Removes a profile definition from the registry.
        """
        with self._lock:
            if name not in self._store:
                raise app_exc.ProfileRegistryError.create(
                    code=enums.ProfileRegistryCode.PROFILE_NOT_FOUND,
                    message=f"Cannot unregister. Profile '{name}' not found.",
                    details={"profile_name": name}
                )
            del self._store[name]

    def clear(self):
        """
        Removes all registered profiles. Useful for testing environments.
        """
        with self._lock:
            self._store.clear()


class SimpleSchemaRegistry(BaseRegistry[str, 'BaseModel']):
    """
    Registry for Pydantic BaseModels and dataclasses.
    """
    _registry: Dict[str, Type['BaseModel']] = {}
    _logger = logging.getLogger(__name__).getChild('SimpleSchemaRegistry')

    @overload
    @classmethod
    def register(cls, name: str, component: Type['BaseModel']) -> None: ...

    @overload
    @classmethod
    def register(cls, name: str) -> Callable[[Type['BaseModel']], Type['BaseModel']]: ...

    @classmethod
    def register(cls, name: str, component: Optional[Type['BaseModel']] = None):
        """
        Registers a Pydantic model or dataclass directly or returns a decorator.
        """
        def _validate_and_register(schema_cls: Type['BaseModel']):
            if not (isinstance(schema_cls, type) and (issubclass(schema_cls, BaseModel) or is_dataclass(schema_cls))):
                # Replace TypeError with specific V3 exception
                raise app_exc.SchemaError.create(
                    code=enums.SchemaCode.UNSUPPORTED_SCHEMA_TYPE,
                    message="Component must be a Pydantic BaseModel or a dataclass.",
                    details={
                        "schema_name": name,
                        "received_type": type(schema_cls).__name__,
                        "registry_name": cls.__name__
                    }
                )
            try:
                super(SimpleSchemaRegistry, cls).register(name, schema_cls)
            except app_exc.RegistryError as e:
                # Translate generic 'ALREADY_EXISTS' to specific 'SCHEMA_ALREADY_REGISTERED'
                if e.code_enum == enums.RegistryCode.ITEM_ALREADY_EXISTS:
                    raise app_exc.SchemaError.create(
                        code=enums.SchemaCode.SCHEMA_ALREADY_REGISTERED,
                        details={"schema_name": name, "registry_name": cls.__name__},
                        original_exception=e
                    ) from e
                raise e

        if component is not None:
            _validate_and_register(component)
            return

        def decorator(schema_cls: Type['BaseModel']) -> Type['BaseModel']:
            _validate_and_register(schema_cls)
            return schema_cls
        return decorator

    @overload
    @classmethod
    def get(cls, name: str) -> Type['BaseModel']: ...


    @classmethod
    def get(cls, name: str) -> Type['BaseModel']:
        """
        Retrieves a registered schema by name.
        """
        try:
            return super().get(name)
        except app_exc.RegistryError as e:
            # Translate generic 'NOT_FOUND' to specific 'SCHEMA_NOT_FOUND'
            raise app_exc.SchemaError.create(
                code=enums.SchemaCode.SCHEMA_NOT_FOUND,
                details={"schema_name": name, "registry_name": cls.__name__},
                original_exception=e
            ) from e

    @classmethod
    def unregister(cls, name: str) -> None:
        """
        Unregisters a schema by name.
        """
        try:
            super().unregister(name)
        except app_exc.RegistryError as e:
            # Translate generic 'NOT_FOUND' to specific 'SCHEMA_NOT_FOUND'
            raise app_exc.SchemaError.create(
                code=enums.SchemaCode.SCHEMA_NOT_FOUND,
                message=f"Cannot unregister. Schema '{name}' not found.",
                details={"schema_name": name, "registry_name": cls.__name__},
                original_exception=e
            ) from e