# In PyNast/NastFlow/core/registry.py
from PyNast.ResponseAdapter.registries.v2.base_registry_manager import RegistryManagerF

class TransformationRegistryManager(RegistryManagerF):
    """
    A dedicated registry manager for NASTFlow operation family handlers.
    
    This registry holds instances of IPipelineOperation (e.g., DataTransformHandler, 
    DataAccessHandler). It allows the PipelineExecutor to dynamically look up 
    the correct handler for a given 'operation_family' string at runtime with O(1) complexity.
    """
    pass
