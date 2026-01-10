
from typing import Any, Dict, List, Literal, Optional
from pydantic import field_validator, Field

# Import the base class
from .base import DisplaySection


class CardViewSection(DisplaySection):
    """
    A generic card view section for displaying key-value pairs or simple data.
    For example testing purposes.
    """
    view_type: Literal["card_view"] = "card_view"
    title: str = Field(..., description="Title of the card.")
    data: Dict[str, Any] = Field(..., description="Key-value pairs to display in the card.")
    icon: Optional[str] = Field(None, description="Optional icon name for the card.")

    def __str__(self) -> str:
        """Provides a human-readable summary for this section."""
        return f"[{self.view_type} (Weight: {self.weight})] - Card: {self.title}"