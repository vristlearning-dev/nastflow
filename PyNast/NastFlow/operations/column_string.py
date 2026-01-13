# In PyNast/NastFlow/operations/column_string.py
from __future__ import annotations
from typing import Dict, Any, Optional, List
import pandas as pd
from ..core.interfaces import IPipelineOperation
from ..core.selectors.factory import SelectorFactory, parse_and_validate_selector_dsl


class ColumnStrMethodAccessor:
    """
    A stateful accessor to apply a chain of vectorized string operations
    exclusively on DataFrame column names. The specific operations allowed
    are defined at initialization.

    This class maintains a mutable state of column names (`_current_columns`)
    while preserving a reference to the DataFrame's original columns.
    """

    def __init__(self, df: pd.DataFrame, allowed_ops: set[str]):
        """
        Initializes the accessor with the target DataFrame and a set of
        allowed string operations.

        Args:
            df: The DataFrame whose column names will be transformed.
            allowed_ops: A set of strings representing the allowed .str methods.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError("Input must be a pandas DataFrame.")
        
        self._original_df = df
        # Stores the original column names, remains untouched
        self._initial_columns = df.columns.copy()
        # This is the state that will be mutated by operations
        self._current_columns = df.columns.copy()
        self._allowed_ops = allowed_ops
        self._factory = SelectorFactory()

    def _apply_op_to_index(self, target_index: pd.Index, op_name: str, kwargs: Dict[str, Any]) -> pd.Index:
        """Helper to apply a pandas .str operation to a pandas Index."""
        if op_name not in self._allowed_ops:
            allowed = ", ".join(sorted(list(self._allowed_ops)))
            raise ValueError(f"Operation '{op_name}' is not allowed by this handler. Allowed ops are: [{allowed}]")

        try:
            modified_index = getattr(target_index.str, op_name)(**kwargs)

            if not isinstance(modified_index, pd.Index):
                modified_index = pd.Index(modified_index)

            if len(modified_index) != len(target_index):
                raise ValueError(f"Result length mismatch for operation '{op_name}'.")

            return modified_index
        except Exception as exc:
            raise RuntimeError(f"Failed to apply .str.{op_name} with kwargs={kwargs}") from exc

    def apply_group_operations(self, group: Dict[str, Any]) -> None:
        """
        Processes a single operation group, which includes a selection and
        a list of operations to apply to that selection.
        """
        selection_dsl = group.get("select")
        apply_operations = group.get("apply", [])

        if not apply_operations or selection_dsl is None:
            return

        # 1. Validate the DSL and create the Pydantic spec using the helper
        spec = parse_and_validate_selector_dsl(selection_dsl)

        # 2. Use the factory to build the executable selector object
        selector = self._factory.create_from_spec(spec)

        # 3. Get the index of columns to operate on for this group
        original_selected_index_from_current = selector.select(self._current_columns)

        print("original_selected_index_from_current: ", original_selected_index_from_current)

        if original_selected_index_from_current.empty:
            return

        # 4. Sequentially apply all operations in this group to the selected index
        current_selection_transformed = original_selected_index_from_current.copy()
        for op_config in apply_operations:
            op_name = op_config.get("op")
            kwargs = op_config.get("kwargs", {})
            current_selection_transformed = self._apply_op_to_index(
                current_selection_transformed, op_name, kwargs
            )

        # 5. Update the main _current_columns Index using the transformed names
        # Create a Series for efficient replacement
        current_columns_series = self._current_columns.to_series()
        
        # Create a replacement map (Series) and update the main series
        replacement_series = pd.Series(
            current_selection_transformed.to_numpy(),
            index=original_selected_index_from_current
        )
        current_columns_series.update(replacement_series)
        self._current_columns = pd.Index(current_columns_series)

    def to_df(self) -> pd.DataFrame:
        """
        Finalizes the chain and returns a new DataFrame with modified column names.
        """
        new_df = self._original_df.copy(deep=False)
        new_df.columns = self._current_columns
        print("current new columns: ", self._current_columns)
        return new_df


class ColumnNameStringHandler(IPipelineOperation):
    """
    IPipelineOperation handler for column name string manipulations. This handler
    orchestrates the declarative "chain" of operations using the stateful
    ColumnStrMethodAccessor.
    """
    COLUMN_NAME_OPS: set[str] = {
        "lower", "upper", "title", "capitalize", "swapcase",
        "strip", "lstrip", "rstrip",
        "replace",
        "slice",
        "pad",
        "zfill",
    }

    def execute(
        self,
        dataframe: Optional[pd.DataFrame],
        method: str,
        params: Dict[str, Any],
        **kwargs: Any
    ) -> Optional[pd.DataFrame]:

        if dataframe is None:
            raise ValueError("ColumnNameStringHandler requires an input DataFrame.")

        if method != "chain":
            raise ValueError(f"ColumnNameStringHandler only supports the 'chain' method, not '{method}'.")

        operation_groups = params.get("operations")
        if not isinstance(operation_groups, list):
            raise TypeError("The 'chain' method requires a list of 'operations' in its parameters.")

        accessor = ColumnStrMethodAccessor(dataframe, allowed_ops=self.COLUMN_NAME_OPS)

        for group in operation_groups:
            if not isinstance(group, dict) or "select" not in group or "apply" not in group:
                raise ValueError("Each item in 'operations' must be a dictionary with 'select' and 'apply' keys.")
            
            accessor.apply_group_operations(group)

        return accessor.to_df()
