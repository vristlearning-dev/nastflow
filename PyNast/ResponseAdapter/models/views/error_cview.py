"""
models/views/error_cview.py

This module defines the `ErrorSection`, a specialized DisplaySection for
communicating failures in section building to the client in a structured way.
"""
from typing import Literal, Optional

from pydantic import Field
from .base import DisplaySection


class ErrorSection(DisplaySection):
    """
    A DisplaySection used as a fallback to represent a section that
    failed to build.

    This allows the client to be gracefully informed about a partial failure
    instead of receiving a catastrophic error for the entire response.

    Attributes:
        view_type (Literal['error_section']): The discriminator field.
        failed_section_name (str): The name of the section that failed to build.
        error_message (str): A safe, human-readable error message.
        correlation_id (Optional[str]): The correlation ID for tracing the error.
    """
    view_type: Literal['error_section'] = Field(
        "error_section",
        description="The discriminator for the AnyDisplaySection union."
    )
    failed_section_name: str = Field(
        ...,
        description="The name of the section that failed to build."
    )
    error_message: str = Field(
        "An unexpected error occurred while building this section.",
        description="A safe, human-readable error message explaining the failure."
    )
    correlation_id: Optional[str] = Field(
        None,
        description="The correlation ID associated with the request for error tracing."
    )

    def __str__(self) -> str:
        return f"[ErrorSection for '{self.failed_section_name}' (Weight: {self.weight})]"
