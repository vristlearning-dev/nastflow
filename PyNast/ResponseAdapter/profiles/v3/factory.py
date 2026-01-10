import json
from typing import Any, Dict

from pydantic import ValidationError
from ..v3.profile_models import ResponseProfile

# Import the V3 exception system
from PyNast.ResponseAdapter.exc import exc as app_exc
from PyNast.ResponseAdapter.exc import exc_enum as enums


class ResponseProfileFactory:
    """
    Factory to construct ResponseProfile instances from raw data.

    Responsibilities
    ----------------
    - Parse JSON strings into Python dictionaries.
    - Normalize the payload before validation (optional preprocessing).
    - Validate the final dictionary against the ResponseProfile Pydantic model.
    - Translate raw errors (e.g., JSONDecodeError, ValidationError) into the
      application's standardized V3 exception hierarchy (`ProfileConfigError`).
    - Provide a deterministic, stateless, and side-effect-free construction pipeline.
    """

    # -------------------------------------------------------
    # Public API Entry Points
    # -------------------------------------------------------

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> ResponseProfile:
        """
        Build a ResponseProfile from a Python dictionary.

        Raises
        ------
        ProfileConfigError
            - with code `PROFILE_PARSING_FAILED` if the payload is not a dict.
            - with code `PROFILE_VALIDATION_FAILED` if Pydantic validation fails.
            - with code `PROFILE_CONSTRUCTION_FAILED` for other unexpected errors.
        """
        try:
            cls._ensure_is_dict(payload)
            normalized = cls._normalize(payload)
            return cls._build(normalized)

        except ValidationError as ve:
            # Re-raise Pydantic's error as our standardized V3 exception
            raise app_exc.ProfileConfigError.create(
                code=enums.ProfileConfigCode.PROFILE_VALIDATION_FAILED,
                validation_errors=ve.errors(),
                original_exception=ve
            ) from ve

        except app_exc.ProfileConfigError:
            # Already one of our exceptions, just re-raise
            raise

        except Exception as e:
            # Catch any other unexpected errors during construction
            raise app_exc.ProfileConfigError.create(
                code=enums.ProfileConfigCode.PROFILE_CONSTRUCTION_FAILED,
                message=f"An unexpected error occurred during ResponseProfile construction: {e}",
                original_exception=e
            ) from e

    @classmethod
    def from_json(cls, json_str: str) -> ResponseProfile:
        """
        Build a ResponseProfile from a JSON string.

        Raises
        ------
        ProfileConfigError
            - with code `PROFILE_PARSING_FAILED` if JSON decoding fails.
        """
        try:
            raw = json.loads(json_str)
        except json.JSONDecodeError as e:
            raise app_exc.ProfileConfigError.create(
                code=enums.ProfileConfigCode.PROFILE_PARSING_FAILED,
                message=f"Invalid JSON for ResponseProfile: {e}",
                original_exception=e
            ) from e

        return cls.from_dict(raw)

    # -------------------------------------------------------
    # Internal helpers (private)
    # -------------------------------------------------------

    @staticmethod
    def _ensure_is_dict(payload: Any) -> None:
        """
        Ensure raw input is a dict.
        """
        if not isinstance(payload, dict):
            raise app_exc.ProfileConfigError.create(
                code=enums.ProfileConfigCode.PROFILE_PARSING_FAILED,
                message=f"Expected payload to be a dict, got {type(payload).__name__}"
            )

    @staticmethod
    def _normalize(payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize or preprocess the raw payload.
        For now, simply returns a shallow copy.
        """
        return dict(payload)

    @staticmethod
    def _build(payload: Dict[str, Any]) -> ResponseProfile:
        """
        Actual Pydantic validation + model construction.
        """
        return ResponseProfile(**payload)
