"""
models/base.py

This module defines the foundational, abstract base classes for the 'models'
subpackage. It establishes a common interface and behavior for all
client-facing view section models.

Its primary contributions are:
1.  DisplaySectionValidationError: A custom exception that wraps Pydantic's
    ValidationError, providing a stable, domain-specific error for consumers
    to catch.
2.  DisplaySection (BaseModel): The abstract base model that all specialized
    view sections (e.g., TablesViewSection, PipelineViewSection) must
    inherit from. It provides common fields like 'weight' and enforces
    our custom validation exception.
"""

from typing import Any
from pydantic import BaseModel, Field, ValidationError


class DisplaySectionValidationError(ValueError):
    """
    Custom domain exception raised when a DisplaySection model fails validation.

    This exception acts as a wrapper around Pydantic's internal
    `ValidationError`. Consumers of DisplaySection models (like the
    DisplaySectionAssembler or SectionFactory) can catch this specific error
    without needing to import or depend on Pydantic's internal exceptions.

    Attributes:
        message (str): A high-level error message.
        original_exception (ValidationError): The original exception from
            Pydantic, containing all the detailed validation failures.
        errors (list[dict]): A direct reference to the detailed error list
            from Pydantic (e.g., original_exception.errors()).
    """
    def __init__(self, message: str, original_exception: ValidationError):
        """
        Initializes the custom validation error.

        Args:
            message (str): A high-level, human-readable error message.
            original_exception (ValidationError): The original exception
                raised by Pydantic.
        """
        self.original_exception = original_exception
        self.errors = original_exception.errors()
        super().__init__(f"{message}. Details: {self.errors}")


class DisplaySection(BaseModel):
    """
    The abstract base class for all client-facing display sections.

    This model ensures that all specialized section models (e.g.,
    TablesViewSection, MarkdownSection) share a common structure and
    validation behavior.

    All subclasses will inherit:
    - A 'weight' field for UI rendering order.
    - A 'view_type' discriminator field (as defined in each subclass).
    - A custom constructor that wraps Pydantic validation errors in our
      domain-specific 'DisplaySectionValidationError'.

    Attributes:
        weight (int): A numeric value determining the rendering order in the
            client UI. Lower values are typically rendered first.
    """
    weight: int = Field(
        default=0,
        description="Rendering priority; lower values display first."
    )

    def __init__(self, **data: Any):
        """
Running in a secured environment. Trusting the content.
        Custom constructor to intercept Pydantic's validation process.

        This override wraps the default Pydantic `ValidationError` in our
        domain-specific `DisplaySectionValidationError`. This decouples any
        component that instantiates a section model from Pydantic's
        implementation details.

        Args:
            **data (Any): The raw data (e.g., from a factory) used to
                instantiate the specific section model.

        Raises:
            DisplaySectionValidationError: If the provided data fails
                validation against the specific section model's schema.
        """
        try:
            # This line runs Pydantic's native validation and initialization
            super().__init__(**data)
        except ValidationError as e:
            # If Pydantic's validation fails, we catch it...
            # ...and re-raise it using our custom, domain-specific wrapper.
            raise DisplaySectionValidationError(
                message=f"Validation failed for {self.__class__.__name__}",
                original_exception=e
            ) from e

    def __repr__(self) -> str:
        """
        Provides a developer-friendly, unambiguous representation of the section.
        This will be inherited by all subclasses.
        """
        # Get Pydantic's standard representation of the model's fields
        fields_str = ", ".join(
            f"{key}={value!r}" for key, value in self.__repr_args__()
        )
        return f"{self.__class__.__name__}({fields_str})"

    def __str__(self) -> str:
        """
        Provides a clean, human-readable string for logging.
        This default implementation will be overridden by subclasses
        for more specific descriptions.
        """
        # The 'view_type' field is expected to be on the subclass
        view_type = getattr(self, "view_type", self.__class__.__name__)
        return f"[{view_type} (Weight: {self.weight})]"

