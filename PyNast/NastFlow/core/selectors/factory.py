# PyNast/NastFlow/core/selectors/factory.py
from __future__ import annotations
from typing import Dict, Callable, Any
from pydantic import TypeAdapter, ValidationError
from . import specs
from . import selectors


def parse_and_validate_selector_dsl(dsl_config: Dict[str, Any]) -> specs.SelectorSpec:
    """
    Parses and validates a raw dictionary against the SelectorSpec DSL.

    This helper function uses Pydantic's TypeAdapter to ensure that a given
    dictionary conforms to the complex, discriminated union of `SelectorSpec`
    before it is passed to the factory.

    Args:
        dsl_config: The raw dictionary representing the selector DSL.

    Raises:
        ValueError: If the DSL configuration is invalid, wrapping the
                    original Pydantic `ValidationError`.

    Returns:
        A validated Pydantic SelectorSpec object.
    """
    try:
        adapter = TypeAdapter(specs.SelectorSpec)
        return adapter.validate_python(dsl_config)
    except ValidationError as e:
        # Re-raise as a ValueError for a consistent API error type for consumers
        raise ValueError(f"Invalid Selector DSL configuration: {e}") from e


class SelectorFactory:
    """
    Translates validated SelectorSpec Pydantic models into executable
    ColumnSelector strategy objects. This class is the bridge between the
    declarative configuration and the runtime execution logic.
    """

    def __init__(self):
        """Initializes the factory and maps DSL types to builder methods."""
        self._builders: Dict[str, Callable[[Any], selectors.ColumnSelector]] = {
            "name": self._create_name_selector,
            "names": self._create_names_selector,
            "position": self._create_position_selector,
            "regex_contains": self._create_regex_contains_selector,
            "regex_match": self._create_regex_match_selector,
            "regex_fullmatch": self._create_regex_fullmatch_selector,
            "starts_with": self._create_starts_with_selector,
            "ends_with": self._create_ends_with_selector,
            "equals": self._create_equals_selector,
            "all": self._create_all_selector, # Added AllSelector
            "and": self._create_and_selector,
            "or": self._create_or_selector,
            "not": self._create_not_selector,
        }

    def create_from_spec(self, spec: specs.BaseSelectorSpec) -> selectors.ColumnSelector:
        """
        Public entry point. Creates a tree of ColumnSelector objects
        from a given root SelectorSpec.

        Args:
            spec: A validated Pydantic model representing the selector config.

        Returns:
            An executable ColumnSelector object.
        """
        builder_method = self._builders.get(spec.type)
        if not builder_method:
            raise ValueError(f"No builder found for selector type: '{spec.type}'")

        # Call the appropriate private builder method for this spec type.
        # The 'not' type is handled differently as it's a wrapper.
        if spec.type == 'not':
            selector = builder_method(spec)
        else:
            selector = builder_method(spec)
            # Handle the universal 'negate' flag for all other types.
            if spec.negate:
                return selectors.NotSelector(selector)

        return selector

    # --- Private Builder Methods for Atomic Selectors ---

    def _create_name_selector(self, spec: specs.NameSelectorSpec) -> selectors.NameSelector:
        return selectors.NameSelector(name=spec.value)

    def _create_names_selector(self, spec: specs.NamesSelectorSpec) -> selectors.NamesSelector:
        return selectors.NamesSelector(names=spec.values)

    def _create_position_selector(self, spec: specs.PositionSelectorSpec) -> selectors.PositionSelector:
        # Pydantic validation should ensure either value or start/stop is present.
        return selectors.PositionSelector(
            value=spec.value, start=spec.start, stop=spec.stop, step=spec.step
        )

    def _create_regex_contains_selector(self, spec: specs.RegexContainsSelectorSpec) -> selectors.RegexContainsSelector:
        return selectors.RegexContainsSelector(
            pattern=spec.pattern, case_sensitive=spec.case_sensitive
        )

    def _create_regex_match_selector(self, spec: specs.RegexMatchSelectorSpec) -> selectors.RegexMatchSelector:
        return selectors.RegexMatchSelector(
            pattern=spec.pattern, case_sensitive=spec.case_sensitive
        )

    def _create_regex_fullmatch_selector(self, spec: specs.RegexFullMatchSelectorSpec) -> selectors.RegexFullMatchSelector:
        return selectors.RegexFullMatchSelector(
            pattern=spec.pattern, case_sensitive=spec.case_sensitive
        )

    def _create_starts_with_selector(self, spec: specs.StartsWithSelectorSpec) -> selectors.StartsWithSelector:
        return selectors.StartsWithSelector(
            value=spec.value, case_sensitive=spec.case_sensitive
        )

    def _create_ends_with_selector(self, spec: specs.EndsWithSelectorSpec) -> selectors.EndsWithSelector:
        return selectors.EndsWithSelector(
            value=spec.value, case_sensitive=spec.case_sensitive
        )

    def _create_equals_selector(self, spec: specs.EqualsSelectorSpec) -> selectors.EqualsSelector:
        return selectors.EqualsSelector(
            value=spec.value, case_sensitive=spec.case_sensitive
        )
    
    def _create_all_selector(self, spec: specs.AllSelectorSpec) -> selectors.AllSelector:
        """Builds an AllSelector."""
        return selectors.AllSelector()

    # --- Private Builder Methods for Combinator Selectors ---

    def _create_and_selector(self, spec: specs.AndSelectorSpec) -> selectors.AndSelector:
        """Recursively builds sub-selectors for the 'and' combinator."""
        sub_selectors = [self.create_from_spec(s) for s in spec.selectors]
        return selectors.AndSelector(selectors=sub_selectors)

    def _create_or_selector(self, spec: specs.OrSelectorSpec) -> selectors.OrSelector:
        """Recursively builds sub-selectors for the 'or' combinator."""
        sub_selectors = [self.create_from_spec(s) for s in spec.selectors]
        return selectors.OrSelector(selectors=sub_selectors)

    def _create_not_selector(self, spec: specs.NotSelectorSpec) -> selectors.NotSelector:
        """Recursively builds the sub-selector for the 'not' combinator."""
        # The 'not' type doesn't use the 'negate' flag; it's an explicit wrapper.
        sub_selector = self.create_from_spec(spec.selector)
        return selectors.NotSelector(selector=sub_selector)
