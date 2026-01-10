"""
transformers.py

This module contains concrete implementations of the `ITransformer` interface.

Each class in this module is a self-contained transformer designed for a
specific data manipulation task. They inherit from `BaseTransformer` to ensure
they adhere to the standard lifecycle and error handling of the V2 architecture.

These transformers are registered with the `ResponseIOTransformerRegistry` to
make them discoverable and configurable by the `SyncBuilder`.
"""

import pandas as pd
from typing import Any, Dict

from .base import ResponseTransformer
from .interfaces import ITransformer # For type hinting clarity
from ..adapter.interfaces import IAdapterInput
# from ..registries import ResponseIOTransformerRegistry
from ..exc import exc as app_exc, exc_enum as enums

# OPTIMIZE: we need to change the registry pattern for ResponseTransformers

# @ResponseIOTransformerRegistry.register("passthrough")
class PassthroughTransformer(ResponseTransformer):
    """
    A simple transformer that returns the data as-is.

    It ensures the output is a dictionary, wrapping non-dict data in a
    `{"data": ...}` structure, which makes it safe for the builder's merge step.
    """

    def transform(self, resolved_data: Any, adapter_context: IAdapterInput) -> Dict[str, Any]:
        """
        Performs the passthrough transformation.

        Args:
            resolved_data (Any): The input data from the resolver.
            adapter_context (IAdapterInput): The adapter context (unused).

        Returns:
            Dict[str, Any]: The original data, wrapped in a dict if necessary.
        """
        if isinstance(resolved_data, dict):
            return resolved_data
        return {"data": resolved_data}


# @ResponseIOTransformerRegistry.register("dataframe_to_records")
class DataFrameToRecordsTransformer(ResponseTransformer):
    """
    A transformer that converts a pandas DataFrame into a dictionary of records.

    This is useful for preparing data resolved as a DataFrame for serialization
    into a JSON-compatible format.
    """

    def validate(self, resolved_data: Any, adapter_context: IAdapterInput) -> bool:
        """
        Validates that the input data is a pandas DataFrame.

        Args:
            resolved_data (Any): The input data from the resolver.
            adapter_context (IAdapterInput): The adapter context (unused).

        Returns:
            bool: True if the data is a DataFrame.

        Raises:
            TransformationError: If the data is not a DataFrame.
        """
        if not isinstance(resolved_data, pd.DataFrame):
                raise app_exc.TransformationError.create(
                    code=enums.TransformationCode.INVALID_INPUT_TYPE,
                    message="Input for this transformer must be a pandas DataFrame.",
                    details={
                        "transformer_name": self.__class__.__name__,
                        "expected_type": "pandas.DataFrame",
                        "received_type": type(resolved_data).__name__
                    }
               )
        return True

    def transform(self, resolved_data: pd.DataFrame, adapter_context: IAdapterInput) -> Dict[str, Any]:
        """
        Performs the core transformation from a DataFrame to a dictionary.

        The output format is `{"records": [...], "columns": [...]}`.
        The orientation of the records can be controlled via `transformer_kwargs`
        in the `TransformerConfig`.

        Args:
            resolved_data (pd.DataFrame): The validated DataFrame.
            adapter_context (IAdapterInput): The adapter context (unused).

        Returns:
            Dict[str, Any]: A dictionary containing the records and columns.
        """
        if self.config.transformer_kwargs is not None:
            # Get the orientation from config, defaulting to 'records'
            orient = self.config.transformer_kwargs.get("orient", "records")

        return {
            "records": resolved_data.to_dict(orient=orient),
            "columns": list(resolved_data.columns)
        }