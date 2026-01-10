from __future__ import annotations
import logging
from typing import Type, Callable, overload, Optional, TYPE_CHECKING

from .base import BaseRegistry

if TYPE_CHECKING:
    from ..resolvers.resolver_base import BaseResolver


class DataSourceResolverRegistry(BaseRegistry[str, 'BaseResolver']):
    """
    Registry for data source resolver classes.
    Maps a string name (e.g., "response") to a concrete BaseResolver subclass.
    """
    _logger = logging.getLogger(__name__).getChild("DataSourceResolverRegistry")

    @overload
    @classmethod
    def register(cls, name: str, component: Type['BaseResolver']) -> None: ...

    @overload
    @classmethod
    def register(cls, name: str) -> Callable[[Type['BaseResolver']], Type['BaseResolver']]: ...

    @classmethod
    def register(cls, name: str, component: Optional[Type['BaseResolver']] = None):
        """
        Registers a resolver class directly or returns a decorator for registration.
        This method now relies on the base class to raise a V3-compliant exception
        if a component is already registered.
        """
        if component is not None:
            super().register(name, component)
            return

        def decorator(resolver_cls: Type['BaseResolver']) -> Type['BaseResolver']:
            super(DataSourceResolverRegistry, cls).register(name, resolver_cls)
            return resolver_cls
        return decorator

    @classmethod
    def get(cls, name: str) -> Type['BaseResolver']:
        """
        Retrieve a resolver class by name. Relies on the base class to raise
        a V3-compliant RegistryItemNotFoundError if not found.
        """
        return super().get(name)

    @classmethod
    def unregister(cls, name: str) -> None:
        """
        Remove a registered resolver class. Relies on the base class to raise
        a V3-compliant RegistryItemNotFoundError if not found.
        """
        super().unregister(name)
