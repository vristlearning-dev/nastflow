from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
# from ..profiles.profile_models import DataSourceConfig
from ..profiles.v3 import profile_models as pm
# Import at top of file
from ..exc import exc as app_exc, exc_enum as enums


class BaseResolver(ABC):
    """
    Abstract base class for all data resolvers.

    Implements:
    - resolve(): for synchronous resolution
    - aresolve(): for asynchronous resolution

    Takes:
    - source_config: DataSourceConfig containing resolution config (e.g. source name, path)
    - data_context: the context object from which to resolve data

    Raises:
        TypeValidationFailure: if source_config is not a DataSourceConfig instance.
    
    """

    def __init__(self, source_config: pm.DataSourceConfig, data_context: Any):
        self.source_config = source_config
        self.data_context = data_context

        self._validate_config()


    def _validate_config(self) -> None:
        """
        Ensures config is a valid DataSourceConfig instance.
        """
        if not isinstance(self.source_config, pm.DataSourceConfig):
            raise app_exc.TypeValidationFailure.create(
                code=enums.ValidationCode.GENERIC_TYPE_FAILURE,
                message=f"BaseResolver expects DataSourceConfig, got {type(self.source_config).__name__}",
                details={
                    "component": self.__class__.__name__,
                    "expected_type": "DataSourceConfig",
                    "received_type": type(self.source_config).__name__
                }
            )

    @abstractmethod
    def resolve(self) -> Any:
        """Synchronous resolution logic."""
        pass

    @abstractmethod
    async def aresolve(self) -> Any:
        """Asynchronous resolution logic (optional override)."""
        pass