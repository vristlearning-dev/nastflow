from __future__ import annotations
from abc import ABC
import logging
from typing import (
    Any,
    Dict,
    List,
    Optional,
    Type,
    Callable,
    TypeVar,
    Tuple, TYPE_CHECKING, overload
)

# V3 Exception Imports
from ..exc import exc as app_exc, exc_enum as enums
# Note: We import RegistryError from app_exc to catch the V3 exception
from ..exc.exc import RegistryError 

from .base import BaseRegistry, K, T 

if  TYPE_CHECKING:
    from ..transformers.base import ITransformer


# C = TypeVar('C', bound=BaseSectionFactory)
logger = logging.getLogger(__name__)


class ResponseIOTransformerRegistry(BaseRegistry[str, "ITransformer"]):
    """
    Registry for transformer classes, mapping a single name to a transformer type.
    Uses `@overload` to support both direct and decorator-based registration.
    """
    _registry: Dict[str, Type["ITransformer"]] = {}
    _logger = logging.getLogger(__name__).getChild('ResponseIOTransformerRegistry')

    @overload
    @classmethod
    def register(cls, name: str, component: Type["ITransformer"]) -> None: ...

    @overload
    @classmethod
    def register(cls, name: str) -> Callable[[Type["ITransformer"]], Type["ITransformer"]]: ...

    @classmethod
    def register(cls, name: str, component: Optional[Type["ITransformer"]] = None):
        """
        Registers a transformer class directly or returns a decorator.
        Relies on the base class to raise a V3-compliant RegistryError.
        """
        if component is not None:
            super().register(name, component)
            return

        def decorator(transformer_cls: Type["ITransformer"]) -> Type["ITransformer"]:
            super(ResponseIOTransformerRegistry, cls).register(name, transformer_cls)
            return transformer_cls
        return decorator

    @classmethod
    def get(cls, name: str) -> Type["ITransformer"]:
        """
        Retrieves a transformer class by name.
        Relies on the base class to raise a V3-compliant RegistryError.
        """
        return super().get(name)

    @classmethod
    def exists(cls, name: str) -> bool:
        """
        Checks if a transformer exists for the given name.
        """
        return super().exists(name)

    @classmethod
    def unregister(cls, name: str) -> None:
        """
        Unregisters a transformer for the given name.
        Relies on the base class to raise a V3-compliant RegistryError.
        """
        super().unregister(name)

