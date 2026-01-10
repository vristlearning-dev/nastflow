"""
interfaces.py

This module defines the abstract interfaces for the transformer layer.

By defining a strict `ITransformer` contract, we ensure that all transformer
components adhere to a consistent, predictable lifecycle and signature. This
promotes architectural consistency, type safety, and allows the `SyncBuilder`
to interact with any transformer implementation polymorphically.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, TYPE_CHECKING

# Use TYPE_CHECKING to avoid circular imports at runtime
if TYPE_CHECKING:
    from ..profiles.v3.profile_models import TransformerConfig
    from ..adapter.interfaces import IAdapterInput


class ITransformer(ABC):
    """
    Defines the contract for a V2 class-based transformer.

    A transformer is a self-contained, configurable class responsible for
    converting data from a resolver into a structured dictionary suitable for
    final model validation. This interface mandates a full execution lifecycle,
    including validation, to ensure robustness and consistency.
    """

    @abstractmethod
    def __init__(self, transformer_config: 'TransformerConfig'):
        """
        Initializes the transformer with its specific configuration.

        This contract ensures that every transformer is instantiated with a valid
        `TransformerConfig`, making it configurable and reusable.

        Args:
            transformer_config (TransformerConfig): The configuration object
                containing kwargs and other settings for this transformer.
        """
        pass

    @abstractmethod
    def validate(self, resolved_data: Any, adapter_context: 'IAdapterInput') -> bool:
        """
        Validates that the input data is suitable for transformation.

        This method acts as a guard, ensuring that the `transform` method only
        receives data in the expected format. It should raise a specific
        `TransformationError` on failure to provide clear, actionable error
        messages.

        Args:
            resolved_data (Any): The data returned by the resolver.
            adapter_context (IAdapterInput): The full adapter context, allowing
                for validation rules based on the broader request context.

        Returns:
            bool: True if the data is valid.

        Raises:
            TransformationError: If the data is not valid.
        """
        pass

    @abstractmethod
    def transform(self, resolved_data: Any, adapter_context: 'IAdapterInput') -> Dict[str, Any]:
        """
        Executes the core data transformation logic.

        This is the primary method where data is manipulated, reshaped, or
        converted.

        Args:
            resolved_data (Any): The validated data from the resolver.
            adapter_context (IAdapterInput): The full adapter context, providing
                access to metadata or other payload data if needed.

        Returns:
            Dict[str, Any]: A dictionary ready to be merged with ViewConfig
                            data and validated by the builder.
        """
        pass

    @abstractmethod
    def execute(self, resolved_data: Any, adapter_context: 'IAdapterInput') -> Dict[str, Any]:
        """
        Orchestrates the full transformation lifecycle: validate -> transform.

        This is the single entry point for the transformer, called by the
        `SyncBuilder`. It ensures that validation and transformation occur in
        the correct order and within a consistent error-handling boundary.

        Args:
            resolved_data (Any): The raw data from the resolver.
            adapter_context (IAdapterInput): The full adapter context.

        Returns:
            Dict[str, Any]: The final, transformed data dictionary.
        """
        pass
