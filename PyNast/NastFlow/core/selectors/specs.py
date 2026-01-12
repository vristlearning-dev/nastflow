# PyNast/NastFlow/core/selectors/specs.py
from __future__ import annotations
from pydantic import BaseModel, Field, model_validator, ConfigDict
from typing import Literal, Optional, List, Union, Dict, Any, Annotated

class BaseSelectorSpec(BaseModel):
    """
    Base model for all selector specifications.

    This model establishes the common structure for any selector, including its
    `type` discriminator and a universal `negate` flag. All concrete selector
    specifications (both atomic and combinator) must inherit from this base.

    Example Usage (conceptual):
    A raw dictionary like `{"type": "name", "value": "my_column", "negate": true}`
    would be parsed into an instance of a concrete spec (e.g., `NameSelectorSpec`)
    which inherits these base properties.
    """
    type: str = Field(
        ...,
        description=(
            "The unique type identifier for the selector. This field is used "
            "by the factory to determine which selector strategy to instantiate."
        )
    )
    negate: bool = Field(
        default=False,
        description=(
            "If set to true, the final selection produced by this selector "
            "(and any of its children) will be inverted."
        )
    )

    model_config = ConfigDict(extra='forbid')

# --- Atomic Selector Specifications ---

class NameSelectorSpec(BaseSelectorSpec):
    """
    Specification for selecting a single column by its exact name.

    This spec is used when you want to target one specific column.
    Example: `{"type": "name", "value": "Customer_ID"}`
    """
    type: Literal["name"] = Field(
        "name",
        description="The type identifier for the NameSelector."
    )
    value: str = Field(
        ...,
        description="The exact, case-sensitive name of the column to select."
    )

class NamesSelectorSpec(BaseSelectorSpec):
    """
    Specification for selecting multiple columns by a list of exact names.

    This spec is used when you want to target several specific columns.
    Example: `{"type": "names", "values": ["First_Name", "Last_Name"]}`
    """
    type: Literal["names"] = Field(
        "names",
        description="The type identifier for the NamesSelector."
    )
    values: List[str] = Field(
        ...,
        min_length=1,
        description="A list of exact, case-sensitive column names to select."
    )

class PositionSelectorSpec(BaseSelectorSpec):
    """
    Specification for selecting columns by integer position or slice.

    This spec allows selecting columns based on their 0-based integer index.
    You can specify a single position (`value`) or a slice (`start`, `stop`, `step`).
    It's an error to provide both a `value` and slice parameters.

    Examples:
    - Select the first column: `{"type": "position", "value": 0}`
    - Select columns from index 1 (inclusive) to 5 (exclusive): `{"type": "position", "start": 1, "stop": 5}`
    - Select every other column from index 0 to 10: `{"type": "position", "start": 0, "stop": 10, "step": 2}`
    """
    type: Literal["position"] = Field(
        "position",
        description="The type identifier for the PositionSelector."
    )
    value: Optional[int] = Field(
        default=None,
        description="A single integer representing the column's position (e.g., 0 for the first column)."
    )
    start: Optional[int] = Field(
        default=None,
        description="The starting integer position for a slice (inclusive)."
    )
    stop: Optional[int] = Field(
        default=None,
        description="The stopping integer position for a slice (exclusive)."
    )
    step: Optional[int] = Field(
        default=None,
        description="The step or increment for the slice."
    )

    @model_validator(mode='before')
    def check_position_params(cls, values):
        """Ensures either 'value' or ('start' and 'stop') is provided, but not both."""
        has_value = values.get('value') is not None
        has_slice_params = (values.get('start') is not None or values.get('stop') is not None)

        if has_value and has_slice_params:
            raise ValueError("PositionSelectorSpec cannot specify both 'value' and slice parameters ('start'/'stop').")
        if not has_value and not (values.get('start') is not None and values.get('stop') is not None):
            raise ValueError("PositionSelectorSpec requires either 'value' or both 'start' and 'stop'.")
        return values

class RegexContainsSelectorSpec(BaseSelectorSpec):
    """Specification for selecting columns where the name contains a regex pattern."""
    type: Literal["regex_contains"] = Field(
        "regex_contains",
        description="The type identifier for the RegexContainsSelector."
    )
    pattern: str = Field(
        ...,
        description="The regular expression pattern to search for within column names."
    )
    case_sensitive: bool = Field(
        default=True,
        description="If false, the regex pattern will be matched case-insensitively."
    )

class RegexMatchSelectorSpec(BaseSelectorSpec):
    """Specification for selecting columns where the name matches a regex from the start."""
    type: Literal["regex_match"] = Field(
        "regex_match",
        description="The type identifier for the RegexMatchSelector."
    )
    pattern: str = Field(
        ...,
        description="The regular expression pattern to match from the beginning of the column name."
    )
    case_sensitive: bool = Field(
        default=True,
        description="If false, the regex pattern will be matched case-insensitively."
    )

class RegexFullMatchSelectorSpec(BaseSelectorSpec):
    """Specification for selecting columns where the name fully matches a regex."""
    type: Literal["regex_fullmatch"] = Field(
        "regex_fullmatch",
        description="The type identifier for the RegexFullMatchSelector."
    )
    pattern: str = Field(
        ...,
        description="The regular expression that must match the entire column name from start to end."
    )
    case_sensitive: bool = Field(
        default=True,
        description="If false, the regex pattern will be matched case-insensitively."
    )

class StartsWithSelectorSpec(BaseSelectorSpec):
    """Specification for selecting columns where the name starts with a given prefix."""
    type: Literal["starts_with"] = Field(
        "starts_with",
        description="The type identifier for the StartsWithSelector."
    )
    value: str = Field(
        ...,
        description="The prefix string that column names must start with."
    )
    case_sensitive: bool = Field(
        default=True,
        description="If false, the prefix matching will be performed case-insensitively."
    )

class EndsWithSelectorSpec(BaseSelectorSpec):
    """Specification for selecting columns where the name ends with a given suffix."""
    type: Literal["ends_with"] = Field(
        "ends_with",
        description="The type identifier for the EndsWithSelector."
    )
    value: str = Field(
        ...,
        description="The suffix string that column names must end with."
    )
    case_sensitive: bool = Field(
        default=True,
        description="If false, the suffix matching will be performed case-insensitively."
    )

class EqualsSelectorSpec(BaseSelectorSpec):
    """Specification for selecting columns where the name is exactly equal to a string."""
    type: Literal["equals"] = Field(
        "equals",
        description="The type identifier for the EqualsSelector."
    )
    value: str = Field(
        ...,
        description="The string that the column name must be exactly equal to."
    )
    case_sensitive: bool = Field(
        default=True,
        description="If false, the equality comparison will be performed case-insensitively."
    )

class AllSelectorSpec(BaseSelectorSpec):
    """
    Specification for selecting all columns.

    This spec is used when you want to target every column in the DataFrame.
    Example: `{"type": "all"}`
    """
    type: Literal["all"] = Field(
        "all",
        description="The type identifier for the AllSelector."
    )


class AndSelectorSpec(BaseSelectorSpec):
    """
    Specification for a combinator that selects columns matching ALL
    of its nested sub-selectors.
    """
    type: Literal["and"] = Field(
        "and",
        description="The type identifier for the AndSelector."
    )
    selectors: List[SelectorSpec] = Field(
        ...,
        min_length=1,
        description="A list of sub-selectors. The final selection will include columns that match all of them."
    )

class OrSelectorSpec(BaseSelectorSpec):
    """
    Specification for a combinator that selects columns matching ANY
    of its nested sub-selectors.
    """
    type: Literal["or"] = Field(
        "or",
        description="The type identifier for the OrSelector."
    )
    selectors: List[SelectorSpec] = Field(
        ...,
        min_length=1,
        description="A list of sub-selectors. The final selection will include columns that match at least one of them."
    )

class NotSelectorSpec(BaseSelectorSpec):
    """
    Specification for a combinator that inverts the selection of
    its single nested sub-selector.
    """
    type: Literal["not"] = Field(
        "not",
        description="The type identifier for the NotSelector."
    )
    selector: SelectorSpec = Field(
        ...,
        description="The single sub-selector whose result will be inverted."
    )

# --- Combinator Selector Specifications ---

SelectorSpec = Annotated[
    Union[
    NameSelectorSpec,
    NamesSelectorSpec,
    PositionSelectorSpec,
    RegexContainsSelectorSpec,
    RegexMatchSelectorSpec,
    RegexFullMatchSelectorSpec,
    StartsWithSelectorSpec,
    EndsWithSelectorSpec,
    EqualsSelectorSpec,
    AllSelectorSpec,
    AndSelectorSpec,
    OrSelectorSpec,
    NotSelectorSpec,
],
    Field(discriminator="type")
]
