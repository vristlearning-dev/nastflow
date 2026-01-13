# PyNast/NastFlow/config.py
from __future__ import annotations

from .core.registry import TransformationRegistryManager
from .operations.io import DataIOHandler, DATA_IO_REGISTRY
from .operations.transform import DataTransformHandler, DATA_TRANSFORM_REGISTRY
from .operations.column_index import ColumnIndexHandler, ColumnAffixHandler
from .operations.column_string import ColumnNameStringHandler
from .operations.access import DataAccessHandler, DATA_ACCESS_REGISTRY
from .operations.aggregate import DataAggregateHandler, DATA_AGGREGATE_REGISTRY
from .operations.quality import DataQualityHandler, DATA_QUALITY_REGISTRY
from .operations.reshape import DataReshapeHandler, DATA_RESHAPE_REGISTRY
# As new operation families are added, they should be imported and registered here.

def configure_registry() -> TransformationRegistryManager:
    """
    Initializes and configures the TransformationRegistryManager with all available handlers.

    This function acts as the central point for assembling and injecting handler
    dependencies into the core system. It ensures that the engine has a consistent
    set of capabilities.

    Returns:
        A fully configured TransformationRegistryManager instance.
    """
    # 1. Initialize the main registry manager
    registry = TransformationRegistryManager()

    # 2. Instantiate and register all available handlers
    # The key used for registration (e.g., "DataIO") must match the `operation_family`
    # field used in the pipeline step JSON definitions.
    registry.register("DataIO", DataIOHandler(DATA_IO_REGISTRY))
    registry.register("DataTransform", DataTransformHandler(DATA_TRANSFORM_REGISTRY))
    registry.register("DataAccess", DataAccessHandler(DATA_ACCESS_REGISTRY))
    registry.register("DataAggregate", DataAggregateHandler(DATA_AGGREGATE_REGISTRY))
    registry.register("DataQuality", DataQualityHandler(DATA_QUALITY_REGISTRY))
    registry.register("DataReshape", DataReshapeHandler(DATA_RESHAPE_REGISTRY))
    registry.register("ColumnIndex", ColumnIndexHandler())
    registry.register("ColumnAffix", ColumnAffixHandler())
    registry.register("ColumnString", ColumnNameStringHandler())

    # ... Future handlers would be registered here ...

    return registry

# For convenience, a default, pre-configured registry instance can be created
# for easy import across the application where a standard configuration is needed.
default_registry = configure_registry()
