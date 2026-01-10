# =========================
# 🛠 Validation Utilities for ClientViewResponse Models
# Categories: BeforeValidator, AfterValidator, Either, Type Tests
# =========================

# ---------- BEFORE VALIDATORS ----------
from typing import Any, Type

from pydantic import ValidationError


def strip_whitespace(v: str) -> str:
    """BeforeValidator: Remove leading/trailing whitespace from strings."""
    return v.strip() if isinstance(v, str) else v


def normalize_case(v: str, mode: str = "lower") -> str:
    """BeforeValidator: Normalize string case ('lower', 'upper', 'title')."""
    if not isinstance(v, str):
        return v
    return getattr(v, mode)()


def coerce_int(v: Any) -> int:
    """BeforeValidator: Convert numeric strings to integers."""
    try:
        return int(v)
    except (ValueError, TypeError):
        return v


def ensure_list(v: Any) -> list:
    """BeforeValidator: Wrap single values into a list."""
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def slugify_string(v: str) -> str:
    """BeforeValidator: Convert to lowercase hyphen-separated slug."""
    import re
    if not isinstance(v, str):
        return v
    v = v.strip().lower()
    return re.sub(r'[^a-z0-9]+', '-', v).strip('-')


def timestamp_to_iso(v: Any) -> str:
    """BeforeValidator: Convert Unix timestamp to ISO 8601 string."""
    from datetime import datetime
    if isinstance(v, (int, float)):
        return datetime.utcfromtimestamp(v).isoformat()
    return v


# ---------- AFTER VALIDATORS ----------
def validate_enum_member(v: Any, allowed_values: set) -> Any:
    """AfterValidator: Ensure parsed value is in allowed enum members."""
    if v not in allowed_values:
        raise ValueError(f"Invalid value '{v}'. Allowed: {allowed_values}")
    return v


def reject_empty(v: Any) -> Any:
    """AfterValidator: Reject empty strings, None, or empty collections."""
    if v is None or (hasattr(v, '__len__') and len(v) == 0):
        raise ValueError("Value cannot be empty")
    return v


def ensure_dict_keys(v: dict, required_keys: set) -> dict:
    """AfterValidator: Ensure dictionary contains all required keys."""
    missing = required_keys - v.keys()
    if missing:
        raise ValueError(f"Missing keys: {missing}")
    return v


def validate_section_type(v: str, allowed_types: set) -> str:
    """AfterValidator: Ensure section type is allowed."""
    if v not in allowed_types:
        raise ValueError(
            f"Invalid section type '{v}'. Allowed: {allowed_types}")
    return v


def validate_non_empty_list(v: list) -> list:
    """AfterValidator: Ensure list is not empty."""
    if not v:
        raise ValueError("List cannot be empty")
    return v


def derive_severity_from_code(v: int) -> str:
    """AfterValidator: Map HTTP status code to severity level."""
    if 200 <= v < 300:
        return "INFO"
    elif 400 <= v < 500:
        return "WARN"
    elif v >= 500:
        return "ERROR"
    return "DEBUG"


# ---------- EITHER (CAN BE BEFORE OR AFTER) ----------
def trim_and_lower(v: str) -> str:
    """Either: Strip whitespace and lowercase string."""
    return v.strip().lower() if isinstance(v, str) else v


def default_if_none(v: Any, default_value: Any) -> Any:
    """Either: Replace None with default value."""
    return v if v is not None else default_value


def clamp_number(v: int, min_val: int, max_val: int) -> int:
    """Either: Clamp numeric value between min_val and max_val."""
    if not isinstance(v, (int, float)):
        return v
    return max(min(v, max_val), min_val)


# ---------- TYPE TESTS (GENERIC) ----------
def assert_type(v: Any, expected_type: type) -> Any:
    """
    Type Test: Ensure value is of the exact expected type.
    Raises ValueError if type does not match.
    """
    if not isinstance(v, expected_type):
        raise ValueError(
            f"Expected type {expected_type.__name__}, got {type(v).__name__}")
    return v


def assert_subclass(v: Any, expected_base: type) -> Any:
    """
    Type Test: Ensure value's type is a subclass of the expected base class.
    Useful for enforcing interface contracts.
    """
    if not isinstance(v, expected_base):
        raise ValueError(
            f"Value must be a subclass/instance of {expected_base.__name__}")
    return v


def assert_iterable_of(v: Any, element_type: type) -> Any:
    """
    Type Test: Ensure value is iterable and all elements are of element_type.
    """
    if not hasattr(v, "__iter__"):
        raise ValueError("Value must be iterable")
    for i, item in enumerate(v):
        if not isinstance(item, element_type):
            raise ValueError(
                f"Element at index {i} is not {element_type.__name__}")
    return v


def assert_optional_type(v: Any, expected_type: type) -> Any:
    """
    Type Test: Ensure value is None or of expected type.
    """
    if v is not None and not isinstance(v, expected_type):
        raise ValueError(
            f"Expected None or {expected_type.__name__}, got {type(v).__name__}")
    return v


def validate_type(value: Any, expected_type: Type) -> Any:
    """BeforeValidator: Ensure the value is of the expected type."""
    if not isinstance(value, expected_type):
        raise TypeError(
            f"Expected type {expected_type.__name__}, got {type(value).__name__}")
    return value

# --- Before Validation ---


def coerce_to_list(value: Any) -> list:
    if isinstance(value, list):
        return value
    return [value]


def trim_string(value: str) -> str:
    """BeforeValidator: Trim whitespace from strings."""
    if not isinstance(value, str):
        raise TypeError(f"Expected string, got {type(value).__name__}")
    return value.strip()

# --- After Validation ---
# =====================================================================
# Reusable Validator Functions for ValidatedField (ClientViewResponse)
# =====================================================================


def validate_literal(value: str, allowed: set) -> str:
    """BeforeValidator: Ensure the value is in the allowed literal set."""
    if value not in allowed:
        raise ValueError(f"Value '{value}' is not in allowed set {allowed}")
    return value


def ensure_non_empty(value: str) -> str:
    """BeforeValidator: Ensure a string is not empty after trimming."""
    if not value.strip():
        raise ValueError("String cannot be empty")
    return value


def semantic_status_severity_check(fields: dict) -> dict:
    """
    AfterValidator: Ensure logical consistency between status, severity, and error_type.
    Runs after all top-level fields are validated.
    """
    status = fields.get("status")
    severity = fields.get("severity")
    error_type = fields.get("error_type")

    if status == "success" and severity == "ERROR":
        raise ValidationError(
            "Severity 'ERROR' cannot be set when status is 'success'")

    if status == "success" and error_type:
        raise ValidationError(
            "error_type must be None when status is 'success'")

    return fields