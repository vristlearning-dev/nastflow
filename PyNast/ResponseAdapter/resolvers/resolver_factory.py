from typing import Any, Dict
# Import from the correct, non-deprecated registry
from ..registries import DataSourceResolverRegistry
from .resolver_base import BaseResolver
# V3 Exception Imports
from ..exc import exc as app_exc, exc_enum as enums
from ..exc.exc import RegistryError # Import to catch V3 error


class ResolverFactory:
    """
    Factory to create resolver instances from source_config and data_context.
    Looks up the resolver class from DataSourceResolverRegistry based on source_config['name'].
    """

    @staticmethod
    def create(source_config: Dict[str, Any], data_context: Any) -> BaseResolver:
        if not isinstance(source_config, dict):
            raise app_exc.DataSourceError.create(
                code=enums.DataSourceCode.CONFIG_INVALID,
                message="source_config must be a dictionary.",
                details={"received_type": type(source_config).__name__}
            )

        name = source_config.get("name")
        if not name or not isinstance(name, str):
            raise app_exc.DataSourceError.create(
                code=enums.DataSourceCode.CONFIG_INVALID,
                message="source_config must contain a valid 'name' key (string)",
                details={"source_config_keys": list(source_config.keys())}
            )
        
        try:
            # The .get() method will now raise a V3 RegistryError
            resolver_cls = DataSourceResolverRegistry.get(name)
            return resolver_cls(source_config, data_context)
        except RegistryError as e:
            # Re-wrap the registry error as a more specific DataSourceError
            raise app_exc.DataSourceError.create(
                code=enums.DataSourceCode.CONFIG_INVALID,
                message=f"Failed to create resolver: {e.message}",
                details={"resolver_name": name},
                original_exception=e
            ) from e