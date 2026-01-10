"""
base.py

This module provides the foundational `BaseTransformer` class for the V2
transformer architecture. It implements the `ITransformer` interface and
provides a robust, reusable execution lifecycle.

By inheriting from `BaseTransformer`, concrete transformer implementations gain:
- A standardized `execute` method that orchestrates validation and transformation.
- Centralized, consistent error handling that wraps unknown exceptions in a
  specific `TransformationError`.
- A default `validate` method that can be overridden for specific needs.
- Boilerplate reduction, allowing subclasses to focus solely on their core logic.
"""
from typing import Any, Dict
import logging

from .interfaces import ITransformer
from ..adapter.interfaces import IAdapterInput
from ..profiles.v3.profile_models import TransformerConfig
from ..exc import exc as app_exc, exc_enum as enums

logger = logging.getLogger(__name__)

class ResponseTransformer(ITransformer):
    """
    A base implementation of ITransformer that provides a default execution
    lifecycle, including validation, transformation, and centralized error handling.

    This class is designed to be inherited by concrete transformers.
    """
    def __init__(self, transformer_config: TransformerConfig):
        """
        Initializes the transformer and validates its configuration.

        Args:
            transformer_config (TransformerConfig): The configuration object for
                this transformer instance.

        Raises:
            TransformationError: If the provided configuration is not a valid
                `TransformerConfig` instance.
        """
        if not isinstance(transformer_config, TransformerConfig):
            raise app_exc.TransformationError.create(
                code=enums.TransformationCode.CONFIG_INVALID,
                message="Transformer configuration is invalid.",
                details={
                    "transformer_name": self.__class__.__name__,
                    "received_type": type(transformer_config).__name__
                }
            )
        self.config = transformer_config
        logger.debug(f"Initialized {self.__class__.__name__} with config: {self.config}")

    def validate(self, resolved_data: Any, adapter_context: IAdapterInput) -> bool:
        """
        Default validation hook. Returns True by default.

        Subclasses should override this method to provide specific input
        validation logic. It is recommended to raise a `TransformationError`
        with a descriptive message on validation failure.

        Returns:
            bool: True, indicating that the data is valid by default.
        """
        return True

    def transform(self, resolved_data: Any, adapter_context: IAdapterInput) -> Dict[str, Any]:
        """
        Abstract method for core transformation logic.

        Subclasses MUST implement this method to perform their specific data
        manipulation.

        Raises:
            NotImplementedError: If a subclass does not implement this method.
        """
        raise NotImplementedError(f"{self.__class__.__name__} must implement the 'transform' method.")

    def execute(self, resolved_data: Any, adapter_context: IAdapterInput) -> Dict[str, Any]:
        """
        Orchestrates the validation and transformation process with robust
        error handling. This is the primary entry point called by the `SyncBuilder`.

        The lifecycle is as follows:
        1.  Call `self.validate()` to check the input data.
        2.  Call `self.transform()` to perform the core logic.
        3.  Perform a final type check to ensure the output is a dictionary.
        4.  Wrap any unexpected exceptions in a `TransformationError`.

        Args:
            resolved_data (Any): The data from the resolver.
            adapter_context (IAdapterInput): The full adapter context.

        Returns:
            Dict[str, Any]: The final, transformed data dictionary.

        Raises:
            TransformationError: If validation fails, transformation fails, or an
                unexpected error occurs.
        """
        try:
            # 1. Validation Step
            if not self.validate(resolved_data, adapter_context):
                raise app_exc.TransformationError.create(
                    code=enums.TransformationCode.VALIDATION_FAILURE,
                    message="Input data failed validation.",
                    details={
                        "transformer_name": self.__class__.__name__,
                        "input_data_type": type(resolved_data).__name__
                    }
                )
            # 2. Transformation Step
            transformed_data = self.transform(resolved_data, adapter_context)

            # 3. Final Type Check
            if not isinstance(transformed_data, dict):
                raise app_exc.TransformationError.create(
                    code=enums.TransformationCode.VALIDATION_FAILURE,
                    message="Transformation output must be a dictionary.",
                    details={
                        "transformer_name": self.__class__.__name__,
                        "output_type": type(transformed_data).__name__
                    }
                )
            logger.debug(f"{self.__class__.__name__} executed successfully.")
            return transformed_data
        except app_exc.TransformationError as e:
            # Re-raise specific, known transformation errors to preserve context
            logger.error(f"A known error occurred during transformation in {self.__class__.__name__}: {e}")
            raise
        except Exception as e:
            # Wrap unknown/unexpected errors in our specific exception type
            logger.error(f"An unexpected error occurred in {self.__class__.__name__}: {e}", exc_info=True)
            raise app_exc.TransformationError.create(
                code=enums.TransformationCode.TRANSFORMATION_FAILURE,
                message=f"An unexpected error occurred in {self.__class__.__name__}.",
                details={"transformer_name": self.__class__.__name__},
                original_exception=e
            ) from e
