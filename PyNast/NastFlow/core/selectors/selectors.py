# PyNast/NastFlow/core/selectors/selectors.py
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List, Union, Set, Callable, Literal
import pandas as pd
import re # Needed for regex flags and match/fullmatch anchoring if not using built-in pandas options


class ColumnSelector(ABC):
    """
    Abstract base class for all column selection strategies.
    Each selector must implement a `select` method that returns a new
    pandas Index of the selected column names.
    """
    @abstractmethod
    def select(self, columns: pd.Index) -> pd.Index:
        """
        Takes a pandas Index of available column names and returns a new
        Index containing only the selected column names.

        Args:
            columns: The full set of column names to select from.

        Returns:
            A new pandas Index with the selected columns.
        """
        pass

# --- Atomic Selector Implementations ---

class NameSelector(ColumnSelector):
    """Selects a single column by its exact name."""
    def __init__(self, name: str):
        self.name = name

    def select(self, columns: pd.Index) -> pd.Index:
        return columns[columns == self.name]

class NamesSelector(ColumnSelector):
    """Selects multiple columns from an explicit list of names."""
    def __init__(self, names: List[str]):
        self.names_set = set(names)

    def select(self, columns: pd.Index) -> pd.Index:
        return columns[columns.isin(self.names_set)]

class PositionSelector(ColumnSelector):
    """Selects column(s) by integer position or slice."""
    def __init__(self, value: Optional[int] = None, start: Optional[int] = None, stop: Optional[int] = None, step: Optional[int] = None):
        if value is not None:
            self.selection = value
        elif start is not None and stop is not None:
            self.selection = slice(start, stop, step)
        else:
            raise ValueError("PositionSelector requires either 'value' (int) or 'start' and 'stop' (for slice).")

    def select(self, columns: pd.Index) -> pd.Index:
        result = columns[self.selection]
        if isinstance(result, str):
            return pd.Index([result])
        return result

class RegexContainsSelector(ColumnSelector):
    """Selects columns whose names contain a regex pattern."""
    def __init__(self, pattern: str, case_sensitive: bool = True):
        self.pattern = pattern
        self.case_sensitive = case_sensitive

    def select(self, columns: pd.Index) -> pd.Index:
        mask = columns.str.contains(self.pattern, case=self.case_sensitive, regex=True, na=False)
        return columns[mask]

class RegexMatchSelector(ColumnSelector):
    """Selects columns whose names match a regex from the start."""
    def __init__(self, pattern: str, case_sensitive: bool = True):
        self.pattern = pattern
        self.case_sensitive = case_sensitive

    def select(self, columns: pd.Index) -> pd.Index:
        # pd.Series.str.match implicitly anchors to start, but not end.
        # So we don't need to add ^ explicitly.
        mask = columns.str.match(self.pattern, case=self.case_sensitive, na=False)
        return columns[mask]

class RegexFullMatchSelector(ColumnSelector):
    """Selects columns whose names fully match a regex (anchored start and end)."""
    def __init__(self, pattern: str, case_sensitive: bool = True):
        self.pattern = pattern
        self.case_sensitive = case_sensitive

    def select(self, columns: pd.Index) -> pd.Index:
        # Ensure pattern matches the entire string
        full_pattern = f"^{self.pattern}$"
        mask = columns.str.match(full_pattern, case=self.case_sensitive, na=False)
        return columns[mask]

class StartsWithSelector(ColumnSelector):
    """Selects columns starting with a given prefix."""
    def __init__(self, value: str, case_sensitive: bool = True):
        self.value = value
        self.case_sensitive = case_sensitive

    def select(self, columns: pd.Index) -> pd.Index:
        if self.case_sensitive:
            return columns[columns.str.startswith(self.value, na=False)]
        else:
            # Case-insensitive startswith requires regex with IGNORECASE flag
            pattern = re.compile(f"^{re.escape(self.value)}", re.IGNORECASE)
            mask = columns.str.contains(pattern, regex=True, na=False)
            return columns[mask]

class EndsWithSelector(ColumnSelector):
    """Selects columns ending with a given suffix."""
    def __init__(self, value: str, case_sensitive: bool = True):
        self.value = value
        self.case_sensitive = case_sensitive

    def select(self, columns: pd.Index) -> pd.Index:
        if self.case_sensitive:
            return columns[columns.str.endswith(self.value, na=False)]
        else:
            # Case-insensitive endswith requires regex with IGNORECASE flag
            pattern = re.compile(f"{re.escape(self.value)}$", re.IGNORECASE)
            mask = columns.str.contains(pattern, regex=True, na=False)
            return columns[mask]

class EqualsSelector(ColumnSelector):
    """Selects columns that are exactly equal to a given string."""
    def __init__(self, value: str, case_sensitive: bool = True):
        self.value = value
        self.case_sensitive = case_sensitive

    def select(self, columns: pd.Index) -> pd.Index:
        if self.case_sensitive:
            return columns[columns == self.value]
        else:
            return columns[columns.str.lower() == self.value.lower()]

# --- Combinator Selector Implementations ---

class AndSelector(ColumnSelector):
    """Selects columns that match ALL of the provided sub-selectors."""
    def __init__(self, selectors: List[ColumnSelector]):
        if not selectors:
            raise ValueError("AndSelector requires at least one sub-selector.")
        self.selectors = selectors

    def select(self, columns: pd.Index) -> pd.Index:
        # Start with the full set of columns and progressively filter it down
        selected_columns = columns.copy() # Operate on a copy to ensure original index is not modified
        for selector in self.selectors:
            # Pass the already selected columns to the next selector
            selected_columns = selector.select(selected_columns)
            if selected_columns.empty: # Optimization: if no columns remain, no need to check further
                break
        return selected_columns


class OrSelector(ColumnSelector):
    """Selects columns that match ANY of the provided sub-selectors."""
    def __init__(self, selectors: List[ColumnSelector]):
        if not selectors:
            raise ValueError("OrSelector requires at least one sub-selector.")
        self.selectors = selectors

    def select(self, columns: pd.Index) -> pd.Index:
        # Start with an empty set and progressively add matching columns
        selected_labels: Set[str] = set()
        for selector in self.selectors:
            result_index = selector.select(columns)
            selected_labels.update(result_index.to_list())
        
        # Return a pandas Index that preserves the original order by filtering
        # the original 'columns' Index using the collected labels.
        return columns[columns.isin(selected_labels)]


class NotSelector(ColumnSelector):
    """Inverts a selection, returning all columns that DO NOT match the sub-selector."""
    def __init__(self, selector: ColumnSelector):
        self.selector = selector

    def select(self, columns: pd.Index) -> pd.Index:
        columns_to_exclude = self.selector.select(columns)
        return columns.difference(columns_to_exclude)

class AllSelector(ColumnSelector):
    """Selects all columns."""
    def select(self, columns: pd.Index) -> pd.Index:
        """Returns the full index of available columns."""
        return columns