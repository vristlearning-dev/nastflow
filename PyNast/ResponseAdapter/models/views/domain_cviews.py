"""
models/view.py

This module defines the concrete, client-facing View Section models.
These models represent the specific components that will be rendered in the UI.

Each model:
- Inherits from `models.base.DisplaySection`.
- Consumes corresponding domain schemas from `models.domain`.
- Defines a `view_type` literal string, which acts as the discriminator
  for the Tagged Union.
- Overrides the `__str__` method for descriptive logging.
- Inherits the custom `__init__` (with error wrapping) and `__repr__`
  from the base class.
"""

from typing import Any, Dict, List, Literal
from pydantic import field_validator

# Import the base class
from .base import DisplaySection

# Import the domain schemas this view will consume
from ..schemas.domain_schema import (
    TableSchema,
    PipelineSchema,
    LayerSchema,
    ProjectDetailSchema,
    ErrorSummarySchema,
    DataFrameTableSchema
)


class TablesViewSection(DisplaySection):
    """
    Section that renders active tables to the client view.
    It consumes a list of TableSchema domain models.
    """
    view_type: Literal["tables_view"] = "tables_view"
    tables: List[TableSchema]

    @field_validator('tables', mode='after')
    def only_active(cls, v: List[TableSchema]) -> List[TableSchema]:
        """
        Validator to filter out any tables that are not marked active.
        This ensures only active tables are sent to the client.
        """
        # Note: Assumes TableSchema has an 'is_active' bool field.
        # If not, this validator logic would need to be adjusted.
        return [t for t in v if getattr(t, 'is_active', True)]

    def __str__(self) -> str:
        """Provides a human-readable summary for this section."""
        return f"[{self.view_type} (Weight: {self.weight})] - Displaying {len(self.tables)} active tables."


class PipelineViewSection(DisplaySection):
    """
    Section describing the pipeline operations associated with tables.
    It consumes a list of PipelineSchema domain models.
    """
    view_type: Literal["pipeline_view"] = "pipeline_view"
    pipelines: List[PipelineSchema]

    def __str__(self) -> str:
        """Provides a human-readable summary for this section."""
        return f"[{self.view_type} (Weight: {self.weight})] - Displaying {len(self.pipelines)} pipelines."


class LayerViewSection(DisplaySection):
    """
    Section representing the layer hierarchy.
    It consumes a list of LayerSchema domain models.
    """
    view_type: Literal["layer_view"] = "layer_view"
    layers: List[LayerSchema]

    def __str__(self) -> str:
        """Provides a human-readable summary for this section."""
        return f"[{self.view_type} (Weight: {self.weight})] - Displaying {len(self.layers)} layers."


class ProjectViewSection(DisplaySection):
    """
    Section that renders project-level details.
    It consumes a ProjectDetailSchema domain model.
    """
    view_type: Literal["project_view"] = "project_view"
    project: ProjectDetailSchema

    def __str__(self) -> str:
        """Provides a human-readable summary for this section."""
        project_name = getattr(self.project, 'name', 'Unknown Project')
        return f"[{self.view_type} (Weight: {self.weight})] - Displaying details for project: {project_name}"


class ErrorViewSection(DisplaySection):
    """
    Section representing client-facing error information.
    It consumes a list of ErrorSummarySchema domain models.
    """
    view_type: Literal["error_view"] = "error_view"
    errors: List[ErrorSummarySchema]

    def __str__(self) -> str:
        """Provides a human-readable summary for this section."""
        return f"[{self.view_type} (Weight: {self.weight})] - Displaying {len(self.errors)} error(s)."


class RecordViewSection(DisplaySection):
    """
    Section representing a generic data record or dataframe view.
    It consumes a list of DataFrameTableSchema domain models.
    """
    view_type: Literal["record_view"] = "record_view"
    tables: List[DataFrameTableSchema]

    def __str__(self) -> str:
        """Provides a human-readable summary for this section."""
        return f"[{self.view_type} (Weight: {self.weight})] - Displaying {len(self.tables)} data record table(s)."


# -----------============-----------============-----------============ #

NINJA_MODEL_SCHEMAS = [
        TablesViewSection,
        PipelineViewSection,
        LayerViewSection,
        ProjectViewSection,
        ErrorViewSection,
        RecordViewSection
        # Add new section models here
    ]