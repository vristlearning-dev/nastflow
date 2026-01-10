"""
typing.py

This module provides utilities for type validation within the V2 ResponseAdapter
transformer pipeline. It includes a flexible registry for mapping string type
identifiers to validation strategies and a `TypeValidator` class that leverages
Pydantic's `TypeAdapter` for robust data validation.

This system allows for declarative type contracts (`consumes`, `produces`)
within the `ResponseProfile` and enforces these contracts at runtime, ensuring
data integrity and preventing type mismatches between pipeline components.
"""
from __future__ import annotations
import pandas as pd
from typing import Any, Dict, List, Type, Callable, Union

from pydantic import TypeAdapter, ValidationError

from PyNast.ResponseAdapter.exc import exc as app_exc, exc_enum as enums
TransformationError = app_exc.TransformationError
TypeValidationFailure = app_exc.TypeValidationFailure



# --- Custom Validation Logic Functions ---
# These functions are used by TYPE_REGISTRY entries where is_pydantic_check is False

def is_dict_with_records(data: Any) -> bool:
    """
    Checks if data is a dictionary that contains a 'records' key,
    and the value associated with 'records' is a list.
    """
    return (
        isinstance(data, dict) and
        "records" in data and
        isinstance(data["records"], list)
    )


def is_dict_with_columns(data: Any) -> bool:
    """
    Checks if data is a dictionary that contains a 'columns' key,
    and the value associated with 'columns' is a list.
    """
    return (
        isinstance(data, dict) and
        "columns" in data and
        isinstance(data["columns"], list)
    )





# --- 1. V2 Type Registry ---
# Maps string identifiers from ResponseProfile to a dictionary defining
# the validation strategy for that type.





TYPE_REGISTRY: Dict[str, Dict[str, Any]] 
"""
Each entry in the TYPE_REGISTRY defines how a specific type string,
used in `consumes` and `produces` fields of `TransformerConfig`,
should be validated.

```python
Structure of each entry:
{
  "type": Union[Type, Any],  # The Python type hint or class for Pydantic's TypeAdapter,
                             # or for isinstance check.
  "is_pydantic_check": bool, # If True, Pydantic's TypeAdapter is used.
                             # If False, `validator` or `isinstance` is used.
  "validator": Optional[Callable[[Any], bool]], # A custom function to validate data.
                                                       # Only used if `is_pydantic_check` is False.
                                                       # If None, a simple `isinstance` check is performed.
}
```
Example:
- "pandas.DataFrame": Uses `isinstance(data, pd.DataFrame)`.
- "dict": Uses `TypeAdapter(Dict[str, Any]).validate_python(data)`.
- "dict.records": Uses the custom `is_dict_with_records` function.

"""

# OPTIMIZE: currently type registry does not use reference reuse, meaning
# if we a already define `record` as Record and want to define `list.records` then
# it should use the existing `record` type definition inside list that will
# help use to auto create many of the type define even we don't define them explicitly.
TYPE_REGISTRY= {
    
    "pandas.DataFrame": {
        "type": pd.DataFrame,
        "is_pydantic_check": False, # Use isinstance check
        "validator": None, # No custom logic needed, isinstance is enough
    },
    "dict": {
        "type": Dict[str, Any],
        "is_pydantic_check": True, # Use TypeAdapter
    },
    "list": {
        "type": List[Any],
        "is_pydantic_check": True, # Use TypeAdapter
    },
    "list.dicts": {
        "type": List[Dict[str,Any]],
        "is_pydantic_check": True, # Use TypeAdapter
    },
    "str": {
        "type": str,
        "is_pydantic_check": True, # Use TypeAdapter
    },
    "int": {
        "type": int,
        "is_pydantic_check": True,
    },
    "float": {
        "type": float,
        "is_pydantic_check": True,
    },
    "bool": {
        "type": bool,
        "is_pydantic_check": True,
    },
    "Any": {
        "type": Any,
        "is_pydantic_check": True, # TypeAdapter can validate 'Any' (always passes)
    },
    # --- Custom/Semantic Types with validator ---
    "dict.records": {
        "type": Dict[str, Any], # Base type for TypeAdapter if is_pydantic_check is True
        "is_pydantic_check": False, # Custom logic handles the structure
        "validator": is_dict_with_records,
    },
    "dict.columns": {
        "type": Dict[str, Any],
        "is_pydantic_check": False,
        "validator": is_dict_with_columns,
    },
    # Add more complex types as needed, e.g., "list[str]", "dict[str, int]", etc.
}


# --- 2. Type Validator Utility ---
class TypeValidator:
    """
    A flexible utility for validating data against registered type identifiers.

    It uses a combination of Pydantic's `TypeAdapter`, custom validation functions,
    and simple `isinstance` checks based on the `TYPE_REGISTRY` configuration.
    All validation failures are wrapped in a `TypeValidationFailure` for consistent
    error handling within the transformation pipeline.
    """

    @staticmethod
    def _format_pydantic_errors(errors: list[dict[str, Any]]) -> dict[str, str]:
        """Formats Pydantic's verbose error list into a simple key-value dict."""
        return {".".join(map(str, e.get("loc", []))): e.get("msg") for e in errors}

    @staticmethod
    def _validate_with_pydantic(data: Any, target_type: Type[Any], type_string: str):
        """
        Validates data using Pydantic's TypeAdapter.

        Args:
            data (Any): The data to validate.
            target_type (Type[Any]): The Python type to validate against.
            type_string (str): The string identifier of the type.

        Raises:
            TypeValidationFailure: If Pydantic validation fails.
        """
        try:
            TypeAdapter(target_type).validate_python(data)
        except ValidationError as e:
            formatted_details = {
                "validation_errors": TypeValidator._format_pydantic_errors(e.errors()),
                "pydantic_raw_errors": e.errors()
            }
            raise TypeValidationFailure(
                message=f"Pydantic validation failed for type '{type_string}'.",
                code=enums.ValidationCode.PYDANTIC_VALIDATION_FAILURE,
                expected_type=type_string,
                received_type=type(data).__name__,
                details=formatted_details
            ) from e

    @staticmethod
    def _validate_with_custom_logic(data: Any, validator: Callable[[Any], bool], type_string: str):
        """
        Validates data using a custom validation function.

        Args:
            data (Any): The data to validate.
            validator (Callable[[Any], bool]): The custom validation function.
            type_string (str): The string identifier of the type.

        Raises:
            TypeValidationFailure: If the validator is not callable or validation fails.
        """
        if not callable(validator):
            raise TypeValidationFailure(
                message=f"Config error: validator for '{type_string}' is not callable.",
                code=enums.ValidationCode.VALIDATOR_NOT_CALLABLE,
                expected_type=type_string,
                details={"logic_type": type(validator).__name__}
            )
        if not validator(data):
            raise TypeValidationFailure(
                message=f"Custom data validation validation for type '{type_string}' with {validator.__name__} & data type '{type(data).__name__}' failed.",
                code=enums.ValidationCode.CUSTOM_VALIDATION_FAILURE,
                expected_type=type_string,
                received_type=type(data).__name__,
                details={"data_type": type(data).__name__}
            )

    @staticmethod
    def _validate_with_isinstance(data: Any, target_type: Type[Any], type_string: str):
        """
        Validates data using a simple isinstance check.

        Args:
            data (Any): The data to validate.
            target_type (Type[Any]): The Python type to check against.
            type_string (str): The string identifier of the type.

        Raises:
            TypeValidationFailure: If the data is not an instance of the target type.
        """
        if not isinstance(data, target_type):
            raise TypeValidationFailure(
                message=f"Input should be an instance of {target_type.__name__}, not {type(data).__name__}.",
                code=enums.ValidationCode.INSTANCE_TYPE_MISMATCH,
                expected_type=type_string,
                received_type=type(data).__name__,
                details={"expected_type": target_type.__name__, "received_type": type(data).__name__}
            )

    @staticmethod
    def validate(data: Any, type_string: str):
        """
        Validates data against a type identifier using the configured strategy.

        Args:
            data (Any): The data to validate.
            type_string (str): The string identifier for the type (e.g., "pandas.DataFrame",
                               "dict.records", "list").

        Raises:
            TypeValidationFailure: If the `type_string` is unknown, the `validator`
                is not callable, or the data does not conform to the specified type.
        """
        if type_string not in TYPE_REGISTRY:
            raise TypeValidationFailure(
                message=f"Unknown type identifier: '{type_string}'. Please add it to TYPE_REGISTRY.",
                code=enums.ValidationCode.UNKNOWN_TYPE_IDENTIFIER,
                expected_type=type_string,
                details={"type_string": type_string}
            )

        config = TYPE_REGISTRY[type_string]
        target_type = config["type"]
        is_pydantic_check = config.get("is_pydantic_check", False)
        validator = config.get("validator")

        try:
            if is_pydantic_check:
                TypeValidator._validate_with_pydantic(data, target_type, type_string)

            elif validator:
                TypeValidator._validate_with_custom_logic(data, validator, type_string)

            else:
                TypeValidator._validate_with_isinstance(data, target_type, type_string)

        except TypeValidationFailure:
            # Re-raise our own TypeValidationFailure directly
            raise
        except Exception as e:
            # Catch any other unexpected errors and wrap them
            raise TypeValidationFailure(
                message=f"An unexpected error occurred during type validation for '{type_string}'.",
                code=enums.ValidationCode.GENERIC_TYPE_FAILURE,
                expected_type=type_string,
                received_type=type(data).__name__,
                details={
                    "type_string": type_string,
                    "data_type": type(data).__name__
                },
                original_exception=e
            ) from e
