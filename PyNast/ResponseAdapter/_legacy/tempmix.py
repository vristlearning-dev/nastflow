"""
This module contains the `MixResponse` Pydantic v2 model, which is the
**new, recommended, and production-ready** way to represent a combined
internal and client-facing response.

DEPRECATED: **OBSOLETE/DEPRECATED DOCSTRING FOR `MixResponse_v1` (from `PyNast.services.ResponseBuilder.MixResponse`):**

The original `MixResponse` (now `MixResponse_v1` in `PyNast.services.ResponseBuilder.MixResponse`)
was a brittle, hard-checked class that relied on `isinstance` checks against
legacy `BaseResponse` and `ClientViewResponse` types. This approach had several
significant limitations:

1.  **Lack of Flexibility**: It strictly required pre-instantiated objects of
    `BaseResponse` and `ClientViewResponse`. It could not gracefully handle
    dictionary representations of these responses, making deserialization
    from JSON or other data sources cumbersome and requiring manual
    pre-processing.

2.  **Limited Validation**: The `isinstance` checks provided only basic type
    validation. It offered no deep validation of the *contents* of the
    `BaseResponse` or `ClientViewResponse` objects, meaning that malformed
    internal or client responses could still be wrapped, leading to runtime
    errors downstream.

3.  **Tight Coupling**: It was tightly coupled to the exact class hierarchy
    of `BaseResponse` and `ClientViewResponse`. Any refactoring or introduction
    of new response types (e.g., Pydantic v2 models) would necessitate
    modifications to `MixResponse_v1` itself, violating the Open/Closed Principle.

4.  **No Pydantic Benefits**: It did not leverage the powerful features of
    Pydantic (e.g., automatic validation, serialization/deserialization,
    type coercion, discriminated unions, `model_validate`) which are crucial
    for building robust, type-safe, and maintainable data models.

5.  **Error Handling**: Its error handling for construction was rudimentary,
    often raising generic `TypeError` exceptions that lacked specific context
    about *why* an object failed to be wrapped.

**NEW ARCHITECTURE WITH `MixResponse` (Pydantic v2 based):**

This new `MixResponse` model completely replaces the functionality of the
old `MixResponse
mix.py

Pydantic v2 production-ready model for MixResponse that composes:
 - BaseResponse (internal server response)
 - ClientViewResponse (client-facing view)

Expectations:
 - BaseResponse and ClientViewResponse are available in your codebase.
 - They ideally implement `.to_dict()` for canonical serialization.
 - If dict-to-instance conversion is needed, those classes should expose
   `from_dict`, `model_validate` (pydantic v2), or accept kwargs in their constructor.
"""

from __future__ import annotations
import json
import logging
import warnings
from typing import Any, Dict, Optional, Type

from pydantic import BaseModel, Field, field_validator, ValidationError

# Adjust these imports to match your project structure
from PyNast.services.responses import BaseResponse
from PyNast.services.client_response import ClientViewResponse

logger = logging.getLogger(__name__)


def _try_construct(klass: Type, value: Any, name: str):
    """
    Try to coerce `value` into an instance of `klass`.

    Order of attempts:
      1. If value is already an instance -> return it
      2. If value is dict-like: try klass.from_dict(...)
      3. Try klass.model_validate(...) (pydantic v2)
      4. Try klass(**value) (constructor)
      5. Fail with TypeError explaining acceptable options
    """
    # 1) already correct type
    if isinstance(value, klass):
        return value

    # For None, let validation layer decide (usually disallowed)
    if value is None:
        raise TypeError(f"{name} cannot be None; expected {klass.__name__} or a convertible dict.")

    # 2) if it's a mapping/dict-like, attempt conversions
    if isinstance(value, dict):
        # try canonical from_dict
        if hasattr(klass, "from_dict") and callable(getattr(klass, "from_dict")):
            try:
                return klass.from_dict(value)
            except Exception as e:
                logger.debug("klass.from_dict failed for %s: %s", klass, e)
                raise TypeError(f"Failed to construct {name} via {klass.__name__}.from_dict: {e}") from e

        # pydantic v2 entrypoint
        if hasattr(klass, "model_validate") and callable(getattr(klass, "model_validate")):
            try:
                return klass.model_validate(value)  # type: ignore[arg-type]
            except Exception as e:
                logger.debug("klass.model_validate failed for %s: %s", klass, e)
                # fall through to next attempts

        # try constructor(**dict)
        try:
            return klass(**value)  # type: ignore[arg-type]
        except Exception as e:
            logger.debug("klass(**dict) failed for %s: %s", klass, e)
            raise TypeError(
                f"Cannot construct {name} from dict: {e}. Provide a {name} instance or "
                f"ensure {klass.__name__} supports `from_dict`, `model_validate`, or accepts kwargs."
            ) from e

    # If it's some other type (e.g., JSON string)
    raise TypeError(f"{name} must be an instance of {klass.__name__} or a dict convertible to it.")


class MixResponse(BaseModel):
    """
    Pydantic v2 model representing the composed response.

    - Immutable (frozen) by default for safe sharing across threads.
    - Accepts instances of BaseResponse/ClientViewResponse or dicts convertible to them.
    """
    internal_response: BaseResponse = Field(..., description="Internal server response.")
    client_response: ClientViewResponse = Field(..., description="Client-facing view response.")

    # Pydantic v2 model config
    model_config = {
        "arbitrary_types_allowed": True,  # BaseResponse etc. may be arbitrary types
        "frozen": True,                   # make instances immutable
        "extra": "forbid",                # disallow extra fields
        # json_encoders can be used by BaseModel.model_dump_json; still we implement to_dict explicitly
        "json_loads": json.loads,
        "json_dumps": json.dumps,
    }

    # Pre-validators: convert dicts -> concrete instances before normal validation
    @field_validator("internal_response", mode="before")
    @classmethod
    def _validate_internal_response(cls, v):
        try:
            return _try_construct(BaseResponse, v, "internal_response")
        except TypeError as e:
            logger.exception("Validation error for internal_response")
            # Convert to pydantic-friendly error
            raise ValueError(str(e)) from e

    @field_validator("client_response", mode="before")
    @classmethod
    def _validate_client_response(cls, v):
        try:
            return _try_construct(ClientViewResponse, v, "client_response")
        except TypeError as e:
            logger.exception("Validation error for client_response")
            raise ValueError(str(e)) from e

    def to_dict(self) -> Dict[str, Any]:
        """
        Serialize to a plain dict using each nested object's canonical serializer if available.
        This intentionally does not rely solely on pydantic's model_dump to ensure we call
        the domain objects' `to_dict()` when present.
        """
        def _serialize(obj: Any):
            # prefer explicit to_dict on domain objects
            if hasattr(obj, "to_dict") and callable(getattr(obj, "to_dict")):
                try:
                    return obj.to_dict()
                except Exception as e:
                    logger.debug("to_dict failed on %s: %s — falling back to str()", type(obj), e)
                    return str(obj)

            # pydantic v2 models often have model_dump()
            if hasattr(obj, "model_dump") and callable(getattr(obj, "model_dump")):
                try:
                    return obj.model_dump()
                except Exception:
                    pass

            # as a last resort try JSON roundtrip
            try:
                return json.loads(json.dumps(obj, default=lambda x: str(x)))
            except Exception:
                return str(obj)

        return {
            "internal_response": _serialize(self.internal_response),
            "client_response": _serialize(self.client_response),
        }

    def to_json(self, *, indent: Optional[int] = None, **json_kwargs) -> str:
        """
        Return JSON string using canonical nested serializations.
        """
        try:
            return json.dumps(self.to_dict(), indent=indent, **json_kwargs)
        except Exception as e:
            logger.exception("Failed to JSON serialize MixResponseModel.")
            raise

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MixResponseModel":
        """
        Construct a MixResponseModel from a dict. The dict may contain nested dicts
        for `internal_response` and `client_response` which will be attempted to be
        converted by `_try_construct`.
        """
        try:
            return cls.model_validate(data)
        except ValidationError as e:
            logger.error("Validation error constructing MixResponseModel from dict: %s", e)
            raise

    @classmethod
    def from_json(cls, s: str) -> "MixResponseModel":
        try:
            payload = json.loads(s)
        except json.JSONDecodeError as e:
            logger.exception("Invalid JSON provided to from_json.")
            raise ValueError("Invalid JSON") from e
        return cls.from_dict(payload)

    def __repr__(self) -> str:
        try:
            internal_ok = getattr(self.internal_response, "is_success", "unknown")
            client_status = getattr(getattr(self.client_response, "status", None), "success", "unknown")
            return f"<MixResponseModel internal_success={internal_ok} client_success={client_status}>"
        except Exception:
            return "<MixResponseModel (unrepresentable)>"

