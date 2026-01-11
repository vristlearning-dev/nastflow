# PyNast/NastFlow/tests/test_factory.py
import pytest
from pydantic import TypeAdapter, ValidationError
import pandas as pd
from typing import Dict

from ..core.selectors.factory import SelectorFactory
from ..core.selectors import specs
from ..core.selectors import selectors


def validate_and_parse_spec(dsl_dict: Dict) -> specs.BaseSelectorSpec:
    """
    Helper function to validate a raw dictionary against the SelectorSpec
    union type using Pydantic's TypeAdapter.
    """
    adapter = TypeAdapter(specs.SelectorSpec)
    return adapter.validate_python(dsl_dict)


class TestSelectorFactory:
    """
    Unit tests for the SelectorFactory, ensuring it correctly translates
    SelectorSpec Pydantic models into executable ColumnSelector objects.
    No mocks are allowed, testing the full conversion logic.
    """

    @pytest.fixture(scope="class")
    def factory(self) -> SelectorFactory:
        """Provides a SelectorFactory instance for testing."""
        return SelectorFactory()

    @pytest.fixture(scope="class")
    def sample_columns(self) -> pd.Index:
        """A sample pandas Index for executing selectors."""
        return pd.Index(["col_A", "col_B", "col_C", "sales_2023", "sales_2024", "temp_col"])

    # --- Atomic Selector Tests ---

    def test_create_name_selector(self, factory: SelectorFactory):
        """Tests creation of NameSelector from its spec."""
        spec = validate_and_parse_spec({"type": "name", "value": "col_A"})
        selector = factory.create_from_spec(spec)
        assert isinstance(selector, selectors.NameSelector)
        assert selector.name == "col_A"

    def test_create_names_selector(self, factory: SelectorFactory):
        """Tests creation of NamesSelector from its spec."""
        spec = validate_and_parse_spec({"type": "names", "values": ["col_A", "col_B"]})
        selector = factory.create_from_spec(spec)
        assert isinstance(selector, selectors.NamesSelector)
        assert selector.names_set == {"col_A", "col_B"}

    def test_create_position_selector_value(self, factory: SelectorFactory):
        """Tests creation of PositionSelector from spec with 'value'."""
        spec = validate_and_parse_spec({"type": "position", "value": 1})
        selector = factory.create_from_spec(spec)
        assert isinstance(selector, selectors.PositionSelector)
        assert selector.selection == 1

    def test_create_position_selector_slice(self, factory: SelectorFactory):
        """Tests creation of PositionSelector from spec with 'start' and 'stop'."""
        spec = validate_and_parse_spec({"type": "position", "start": 0, "stop": 2, "step": 1})
        selector = factory.create_from_spec(spec)
        assert isinstance(selector, selectors.PositionSelector)
        assert selector.selection == slice(0, 2, 1)

    def test_create_regex_contains_selector(self, factory: SelectorFactory):
        """Tests creation of RegexContainsSelector from its spec."""
        spec = validate_and_parse_spec({"type": "regex_contains", "pattern": "sales", "case_sensitive": False})
        selector = factory.create_from_spec(spec)
        assert isinstance(selector, selectors.RegexContainsSelector)
        assert selector.pattern == "sales"
        assert selector.case_sensitive is False

    def test_create_starts_with_selector(self, factory: SelectorFactory):
        """Tests creation of StartsWithSelector from its spec."""
        spec = validate_and_parse_spec({"type": "starts_with", "value": "col_", "case_sensitive": True})
        selector = factory.create_from_spec(spec)
        assert isinstance(selector, selectors.StartsWithSelector)
        assert selector.value == "col_"
        assert selector.case_sensitive is True

    # --- Combinator Selector Tests ---

    def test_create_and_selector(self, factory: SelectorFactory):
        """Tests creation of AndSelector with nested atomic selectors."""
        spec = validate_and_parse_spec({
            "type": "and",
            "selectors": [
                {"type": "starts_with", "value": "col"},
                {"type": "regex_contains", "pattern": "[ABC]"}
            ]
        })
        selector = factory.create_from_spec(spec)
        assert isinstance(selector, selectors.AndSelector)
        assert len(selector.selectors) == 2
        assert isinstance(selector.selectors[0], selectors.StartsWithSelector)
        assert isinstance(selector.selectors[1], selectors.RegexContainsSelector)

    def test_create_or_selector(self, factory: SelectorFactory):
        """Tests creation of OrSelector with nested atomic selectors."""
        spec = validate_and_parse_spec({
            "type": "or",
            "selectors": [
                {"type": "name", "value": "col_A"},
                {"type": "name", "value": "col_C"}
            ]
        })
        selector = factory.create_from_spec(spec)
        assert isinstance(selector, selectors.OrSelector)
        assert len(selector.selectors) == 2
        assert isinstance(selector.selectors[0], selectors.NameSelector)
        assert isinstance(selector.selectors[1], selectors.NameSelector)

    def test_create_not_selector_explicit(self, factory: SelectorFactory):
        """Tests creation of NotSelector with an explicitly defined 'not' spec."""
        spec = validate_and_parse_spec({
            "type": "not",
            "selector": {"type": "name", "value": "temp_col"}
        })
        selector = factory.create_from_spec(spec)
        assert isinstance(selector, selectors.NotSelector)
        assert isinstance(selector.selector, selectors.NameSelector)
        assert selector.selector.name == "temp_col"

    # --- Negate Flag Tests (Implicit NotSelector creation) ---

    def test_negate_flag_on_atomic_selector(self, factory: SelectorFactory, sample_columns: pd.Index):
        """Tests that 'negate: true' on an atomic spec creates an implicit NotSelector."""
        spec = validate_and_parse_spec({"type": "name", "value": "col_A", "negate": True})
        selector = factory.create_from_spec(spec)
        assert isinstance(selector, selectors.NotSelector)
        assert isinstance(selector.selector, selectors.NameSelector)
        assert selector.selector.name == "col_A"
        
        # Verify execution
        result = selector.select(sample_columns)
        expected = pd.Index(["col_B", "col_C", "sales_2023", "sales_2024", "temp_col"])
        assert result.equals(expected)

    def test_negate_flag_on_combinator_selector(self, factory: SelectorFactory, sample_columns: pd.Index):
        """Tests that 'negate: true' on a combinator spec creates an implicit NotSelector."""
        spec = validate_and_parse_spec({
            "type": "and",
            "selectors": [
                {"type": "starts_with", "value": "sales"},
                {"type": "regex_contains", "pattern": "2024"}
            ],
            "negate": True
        })
        selector = factory.create_from_spec(spec)
        assert isinstance(selector, selectors.NotSelector)
        assert isinstance(selector.selector, selectors.AndSelector)
        assert len(selector.selector.selectors) == 2
        
        # Verify execution (expected result should be everything NOT 'sales_2024')
        result = selector.select(sample_columns)
        expected = pd.Index(["col_A", "col_B", "col_C", "sales_2023", "temp_col"])
        assert result.equals(expected)

    # --- Error Handling Tests ---

    def test_unknown_selector_type_raises_validation_error(self):
        """Tests that an unknown selector type raises a ValidationError during parsing."""
        with pytest.raises(ValidationError):
            validate_and_parse_spec({"type": "unknown_type", "value": "test"})

    def test_invalid_spec_raises_validation_error(self):
        """Tests that a structurally invalid spec raises a ValidationError during parsing."""
        with pytest.raises(ValidationError):
            validate_and_parse_spec({"type": "name", "non_existent_field": "x"})