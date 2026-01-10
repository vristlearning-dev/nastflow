""" 
# type: ignore
DEPRECATED: This module is deprecated. The DataSourceResolverRegistry has been
moved to `PyNast/ResponseAdapter/registries/adapter.py` to consolidate
all registries within a single package and simplify imports.

Please update your imports to:
`from ..registries import DataSourceResolverRegistry`
"""


import logging
from typing import Dict, Type, Callable, overload, Optional

from .resolver_base import BaseResolver
from PyNast.ResponseAdapter.exc import exc as app_exc, exc_enum as enums
DataSourceResolverAlreadyRegisteredError = app_exc.RegistryItemAlreadyExistsError
DataSourceResolverNotFoundError = app_exc.RegistryItemNotFoundError

from ..registries import BaseRegistry


class DataSourceResolverRegistry(BaseRegistry[str, BaseResolver]):
    """
    Registry for data source resolver classes.
    Maps a string name (e.g., "response") to a concrete BaseResolver subclass.
    """

    _registry: Dict[str, Type[BaseResolver]] = {}
    _logger = logging.getLogger(__name__).getChild(
        "DataSourceResolverRegistry")

    @overload
    @classmethod
    def register(cls, name: str, component: Type[BaseResolver]) -> None: ...

    @overload
    @classmethod
    def register(cls, name: str) -> Callable[[Type[BaseResolver]], Type[BaseResolver]]: ...

    @classmethod
    def register(cls, name: str, component: Optional[Type[BaseResolver]] = None):
        """
        Registers a resolver class directly or returns a decorator for registration.
        """
        if component is not None:
            try:
                super().register(name, component)
            except RegistryError as e:
                raise DataSourceResolverAlreadyRegisteredError(component_name=name) from e
            return

        def decorator(resolver_cls: Type[BaseResolver]) -> Type[BaseResolver]:
            try:
                super(DataSourceResolverRegistry, cls).register(
                    name, resolver_cls)
                cls._logger.info(
                    f"Registered resolver '{name}' -> {resolver_cls.__name__}")
            except RegistryError:
                raise DataSourceResolverAlreadyRegisteredError(
                    component_name=name)
            return resolver_cls
        return decorator

    @classmethod
    def get(cls, name: str) -> Type[BaseResolver]:
        """
        Retrieve a resolver class by name.
        """
        try:
            return super(DataSourceResolverRegistry, cls).get(name)
        except RegistryError:
            raise DataSourceResolverNotFoundError(component_name=name)

    @classmethod
    def unregister(cls, name: str) -> None:
        """
        Remove a registered resolver class.
        """
        try:
            super(DataSourceResolverRegistry, cls).unregister(name)
        except RegistryError:
            raise DataSourceResolverNotFoundError(component_name=name)