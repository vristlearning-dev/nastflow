"""
RegistryManagerStore (Phase 1) - production-ready minimal implementation

This module implements the Phase 1 (MVP) for the RegistryManagerStore:
- Thread-safe mapping-like container for RegistryManager instances
- Minimal validation to ensure only "registry manager"-like objects are stored
- Mapping protocol compatibility (MutableMapping)
- Simple, well-documented API surface required by RegistryService

Notes
-----
This module intentionally implements a small surface area to keep the
contract stable for subsequent phases. It validates objects using a
structural Protocol to avoid hard imports/circular dependencies.
"""
from __future__ import annotations

from collections.abc import MutableMapping
from typing import Dict, Iterator, Optional, Protocol, runtime_checkable
import threading

# Add V3 exception imports
from ...exc import exc as app_exc
from ...exc import exc_enum as enums

from PyNast.core.services.exceptions import (
    InvalidServiceTypeError,
    ServiceAlreadyRegisteredError,
    ServiceNotFoundError
)

# -----------------------------
# Registry Manager Protocol
# -----------------------------
@runtime_checkable
class RegistryManagerProtocol(Protocol):
    """Structural protocol that a registry manager should satisfy.

    We require a minimal set of methods so the store can validate objects
    without importing concrete registry manager types (avoids circular
    imports and keeps the phase-1 implementation lightweight).
    """

    def get(self, name: str, *args, **kwargs) -> Any:
        ...

    def register(self, name: str, item, *args, **kwargs):
        ...

    def exists(self, name: str) -> bool:
        ...

    def list_all(self) -> list:
        ...

    def unregister(self, name: str) -> None:
        ...


type RegistryManager = RegistryManagerProtocol # <-- NEW ALIAS

# -----------------------------
# RegistryManagerStore (Phase 1)
# -----------------------------
class RegistryManagerStore(MutableMapping):
    """Thread-safe, mapping-like store for registry manager instances.

    Minimal responsibilities (Phase 1):
    - hold registry manager instances keyed by string name
    - provide mapping interface (get/set/del/iter/len)
    - validate added objects implement the RegistryManagerProtocol
    - prevent accidental overwrite unless replace=True

    Usage:
        store = RegistryManagerStore()
        store.add("pydantic", PydanticRegistryManager())
        mgr = store.get("pydantic")
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._registries: Dict[str, RegistryManagerProtocol] = {}

    # -------------------------
    # Core registration API
    # -------------------------
    def add(self, name: str, registry: RegistryManagerProtocol, *, replace: bool = False) -> None:
        """Register a RegistryManager instance under `name`.

        Args:
            name: Unique string identifier for the registry manager.
            registry: An object implementing the minimal RegistryManagerProtocol.
            replace: If True, replace an existing entry with the same name.

        Raises:
            app_exc.RegistryError.create(code=enums.RegistryCode.REGISTRY_CONFIG_INVALID):
                if inputs are of the wrong type or registry does not
                implement the expected protocol.
            app_exc.RegistryError.create(code=enums.RegistryCode.REGISTRY_ALREADY_EXISTS):
                if an entry with `name` already exists and replace is False.
        """
        if not isinstance(name, str):
            raise app_exc.RegistryError.create(
                code=enums.RegistryCode.REGISTRY_CONFIG_INVALID,
                message="Registry name must be a string.",
                details={"received_name_type": type(name).__name__}
            )

        if registry is None:
            raise app_exc.RegistryError.create(
                code=enums.RegistryCode.REGISTRY_CONFIG_INVALID,
                message="Registry manager instance must not be None.",
                details={"registry_name": name}
            )

        # Structural validation using runtime_checkable Protocol
        if not isinstance(registry, RegistryManagerProtocol):
            raise app_exc.RegistryError.create(
                code=enums.RegistryCode.REGISTRY_CONFIG_INVALID,
                message="Registry must implement the RegistryManagerProtocol (get/register/exists/list_all/unregister).",
                details={"registry_name": name, "received_type": type(registry).__name__}
            )

        with self._lock:
            if name in self._registries and not replace:
                raise app_exc.RegistryError.create(
                    code=enums.RegistryCode.REGISTRY_ALREADY_EXISTS,
                    message=f"RegistryManager '{name}' already exists. Pass replace=True to override.",
                    details={"registry_name": name}
                )

            self._registries[name] = registry

    # -------------------------
    # Mapping protocol
    # -------------------------
    def __getitem__(self, key: str) -> RegistryManagerProtocol:
        with self._lock:
            try:
                return self._registries[key]
            except KeyError:
                raise app_exc.RegistryError.create(
                    code=enums.RegistryCode.REGISTRY_NOT_FOUND,
                    message=f"RegistryManager '{key}' not found.",
                    details={"registry_name": key}
                )

    def __setitem__(self, key: str, value: RegistryManagerProtocol) -> None:
        # Reuse add() for validation and overwrite protection
        self.add(key, value)

    def __delitem__(self, key: str) -> None:
        with self._lock:
            del self._registries[key]

    def __iter__(self) -> Iterator[str]:
        # Return a snapshot iterator to avoid mutation races
        with self._lock:
            return iter(list(self._registries.keys()))

    def __len__(self) -> int:
        with self._lock:
            return len(self._registries)

    # -------------------------
    # Convenience APIs (Phase 1)
    # -------------------------
    def get(self, name: str) -> RegistryManagerProtocol:
        """Return the registry manager for `name`.

        Raises ServiceNotFoundError if not present.
        """
        with self._lock:
            try:
                return self._registries[name]
            except KeyError:
                raise app_exc.RegistryError.create(
                    code=enums.RegistryCode.REGISTRY_NOT_FOUND,
                    message=f"RegistryManager '{name}' not found.",
                    details={"registry_name": name}
                )

    def list(self) -> list[str]:
        """Return a list of registered names.

        Note: returns a shallow snapshot to avoid exposing internal state.
        """
        with self._lock:
            return list(self._registries.keys())

    def get_or_none(self, name: str) -> Optional[RegistryManagerProtocol]:
        """Return the registry manager or None if not present (safe lookup)."""
        with self._lock:
            return self._registries.get(name)

    def require(self, name: str) -> RegistryManagerProtocol:
        """Return the registry manager or raise a clear ServiceNotFoundError if missing."""
        with self._lock:
            if name not in self._registries:
                raise app_exc.RegistryError.create(
                    code=enums.RegistryCode.REGISTRY_NOT_FOUND,
                    message=f"Required registry manager '{name}' not found.",
                    details={"registry_name": name}
                )
            return self._registries[name]

    def __contains__(self, key: object) -> bool:
        with self._lock:
            return key in self._registries

    # -------------------------
    # Representation & debugging
    # -------------------------
    def __repr__(self) -> str:
        with self._lock:
            names = ", ".join(sorted(self._registries.keys()))
            return f"<RegistryManagerStore names=[{names}]>"
