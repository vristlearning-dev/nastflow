# PyNast/NastFlow/tests/test_selectors.py
import pytest
import pandas as pd
from ..core.selectors.selectors import (
    ColumnSelector,
    NameSelector,
    NamesSelector,
    PositionSelector,
    RegexContainsSelector,
    RegexMatchSelector,
    RegexFullMatchSelector,
    StartsWithSelector,
    EndsWithSelector,
    EqualsSelector,
    AndSelector,
    OrSelector,
    NotSelector,
)

class TestColumnSelectors:
    """
    Unit tests for the individual ColumnSelector strategy classes.
    """

    @pytest.fixture(scope="class")
    def sample_columns(self) -> pd.Index:
        """A shared fixture providing a sample pandas Index of column names."""
        return pd.Index([
            "customer_id",
            "sales_2023_q1",
            "sales_2024_q1",
            "profit_2024_q1",
            "region",
            "contact_email",
            "support_ticket_id",
            "TEMP_notes"
        ])

    def test_name_selector(self, sample_columns):
        """Tests selecting a single column by its exact name."""
        selector = NameSelector("region")
        result = selector.select(sample_columns)
        expected = pd.Index(["region"])
        assert result.equals(expected)

    def test_names_selector(self, sample_columns):
        """Tests selecting multiple columns from a list of exact names."""
        selector = NamesSelector(["customer_id", "region", "profit_2024_q1"])
        result = selector.select(sample_columns)
        expected = pd.Index(["customer_id", "profit_2024_q1", "region"]) # isin doesn't preserve order
        assert result.equals(expected)

    def test_position_selector_single(self, sample_columns):
        """Tests selecting a single column by its integer position."""
        selector = PositionSelector(value=0)
        result = selector.select(sample_columns)
        expected = pd.Index(["customer_id"])
        assert result.equals(expected)

    def test_position_selector_slice(self, sample_columns):
        """Tests selecting multiple columns by a slice."""
        selector = PositionSelector(start=1, stop=4) # selects indices 1, 2, 3
        result = selector.select(sample_columns)
        expected = pd.Index(["sales_2023_q1", "sales_2024_q1", "profit_2024_q1"])
        assert result.equals(expected)

    def test_regex_contains_selector_case_sensitive(self, sample_columns):
        """Tests regex contains with case sensitivity."""
        selector = RegexContainsSelector(pattern="_q1")
        result = selector.select(sample_columns)
        expected = pd.Index(["sales_2023_q1", "sales_2024_q1", "profit_2024_q1"])
        assert result.equals(expected)

    def test_regex_contains_selector_case_insensitive(self, sample_columns):
        """Tests regex contains with case insensitivity."""
        selector = RegexContainsSelector(pattern="temp", case_sensitive=False)
        result = selector.select(sample_columns)
        expected = pd.Index(["TEMP_notes"])
        assert result.equals(expected)

    def test_starts_with_selector(self, sample_columns):
        """Tests selecting columns that start with a prefix."""
        selector = StartsWithSelector("sales_")
        result = selector.select(sample_columns)
        expected = pd.Index(["sales_2023_q1", "sales_2024_q1"])
        assert result.equals(expected)

    def test_ends_with_selector(self, sample_columns):
        """Tests selecting columns that end with a suffix."""
        selector = EndsWithSelector("_id")
        result = selector.select(sample_columns)
        expected = pd.Index(["customer_id", "support_ticket_id"])
        assert result.equals(expected)
        
    def test_equals_selector_case_sensitive(self, sample_columns):
        """Tests selecting columns with exact equality (case-sensitive)."""
        selector = EqualsSelector("region")
        result = selector.select(sample_columns)
        expected = pd.Index(["region"])
        assert result.equals(expected)

    def test_equals_selector_case_insensitive(self, sample_columns):
        """Tests selecting columns with case-insensitive equality."""
        selector = EqualsSelector("temp_notes", case_sensitive=False)
        result = selector.select(sample_columns)
        expected = pd.Index(["TEMP_notes"])
        assert result.equals(expected)

    def test_and_selector(self, sample_columns):
        """Tests the AND combinator."""
        # Select columns that start with 'sales_' AND end with '_q1'
        selector1 = StartsWithSelector("sales_")
        selector2 = EndsWithSelector("_q1")
        and_selector = AndSelector([selector1, selector2])
        result = and_selector.select(sample_columns)
        expected = pd.Index(["sales_2023_q1", "sales_2024_q1"])
        assert result.equals(expected)

    def test_and_selector_no_match(self, sample_columns):
        """Tests the AND combinator where no columns match all conditions."""
        selector1 = StartsWithSelector("sales_")
        selector2 = StartsWithSelector("profit_")
        and_selector = AndSelector([selector1, selector2])
        result = and_selector.select(sample_columns)
        assert result.empty

    def test_or_selector(self, sample_columns):
        """Tests the OR combinator."""
        # Select columns that start with 'customer' OR 'support'
        selector1 = StartsWithSelector("customer")
        selector2 = StartsWithSelector("support")
        or_selector = OrSelector([selector1, selector2])
        result = or_selector.select(sample_columns)
        expected = pd.Index(["customer_id", "support_ticket_id"])
        # Use sets for order-insensitive comparison in OR logic
        assert set(result) == set(expected)

    def test_not_selector(self, sample_columns):
        """Tests the NOT combinator."""
        # Select all columns that do NOT start with 'sales_'
        selector_to_negate = StartsWithSelector("sales_")
        not_selector = NotSelector(selector_to_negate)
        result = not_selector.select(sample_columns)
        # The result of .difference() is sorted alphabetically.
        expected = pd.Index([
            "TEMP_notes",
            "contact_email",
            "customer_id",
            "profit_2024_q1",
            "region",
            "support_ticket_id"
        ])
        assert result.equals(expected)

    def test_complex_combinator(self, sample_columns):
        """Tests a more complex combination of selectors."""
        # (starts with 'sales_' OR starts with 'profit_') AND ends with '2024_q1'
        sales_selector = StartsWithSelector("sales_")
        profit_selector = StartsWithSelector("profit_")
        or_selector = OrSelector([sales_selector, profit_selector])

        ends_with_selector = EndsWithSelector("2024_q1")
        
        final_selector = AndSelector([or_selector, ends_with_selector])
        result = final_selector.select(sample_columns)
        expected = pd.Index(["sales_2024_q1", "profit_2024_q1"])
        assert result.equals(expected)
