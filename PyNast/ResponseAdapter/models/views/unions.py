"""
models/unions.py

This module defines the Pydantic Tagged Unions for the 'models' subpackage.
It collects concrete models from other modules (like models.view)
and groups them into a single, dynamic, and type-safe union type.

This allows other parts of the application (like the ClientResponse models)
to accept a list of various, specific section types while still
benefiting from Pydantic's automatic, data-driven validation.
"""

from typing import Union, Annotated
from pydantic import Field

# Import all concrete view section models that will be part of the union.
# These models are defined in 'models/view.py' and inherit from
# 'models/base.py'.
# from .domain_cviews import  NINJA_MODEL_SCHEMAS
from .cview import CardViewSection
from .error_cview import ErrorSection


# --- View Section Tagged Union ---

ALL_MODELS_SECTIONS = []


# Add CardViewSection to the list of Ninja Model Schemas
ALL_MODELS_SECTIONS.append(CardViewSection)
ALL_MODELS_SECTIONS.append(ErrorSection)


AnyDisplaySection = Annotated[
    Union[
        CardViewSection,
        ErrorSection
        # Add new section models here
    ],
    # This is the discriminator. Pydantic will look at the 'view_type'
    # field in the raw data (e.g., "tables_view") and automatically
    # select the correct Pydantic model from the Union to validate against.
    Field(discriminator="view_type")
]
"""
This is the main Tagged Union for all client-facing display sections.

It replaces the old generic `DisplaySection` list and provides full,
automatic, type-safe validation for dynamic section lists.

It is the expected type for the 'display' field in the
`ClientSuccessResponse` model.
"""
