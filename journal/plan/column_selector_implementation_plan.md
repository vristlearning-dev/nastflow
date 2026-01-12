
---

## Data Flow Mental Model

This diagram illustrates the end-to-end flow, from the declarative JSON to the final selection of column names.

```
+--------------------------+
|   JSON DSL (User Input)  |
| (e.g., {"type": "name",  |
|      "value": "sales"})  |
+--------------------------+
             |
             v
+--------------------------+
|   Pydantic Validation    |
| (SelectorSpec Models)    |
|  - Validates structure   |
|  - Creates typed object  |
+--------------------------+
             |
             v
+--------------------------+
|  SelectorFactory.create()|
|  - Takes SelectorSpec    |
|  - Instantiates correct  |
|    Strategy object       |
+--------------------------+
             |
             v
+--------------------------+
|  ColumnSelector Object   |
| (e.g., NameSelector)     |
|  - Contains executable   |
|    .select() logic       |
+--------------------------+
             |
             v
+--------------------------+
|   .select(pd.Index)      |
|  - Executes logic on     |
|    pandas Index          |
+--------------------------+
             |
             v
+--------------------------+
| pd.Index (Final Result)  |
| - List of selected names |
+--------------------------+
```

---

## Detailed Step-by-Step Implementation Plan

### Phase 1: Define the Contract - The JSON Schema

1.  **Create `ColumnSelectorSchema.json`:** Create the file at `dataProcessing/Schemas/prototypes/ColumnSelectorSchema.json`.
2.  **Implement the Schema:** Write the formal JSON Schema defining the Selector DSL, including atomic selectors (`name`, `regex_contains`) and combinators (`and`, `or`, `not`).

    ```json
    // Snippet from ColumnSelectorSchema.json
    {
      "oneOf": [
        { "$ref": "#/$defs/NameSelector" },
        { "$ref": "#/$defs/RegexContainsSelector" },
        { "$ref": "#/$defs/AndSelector" }
      ],
      "$defs": {
        "NameSelector": {
          "properties": {
            "type": { "const": "name" },
            "value": { "type": "string" }
          },
          "required": ["type", "value"]
        }
        // ... other definitions
      }
    }
    ```

### Phase 2: Implement Core Logic (Specs & Strategies)

1.  **Create `specs.py`:** Create `PyNast/NastFlow/core/selectors/specs.py`.
2.  **Implement Pydantic `SelectorSpec` Models:** Define all Pydantic models for the declarative selector specifications.

    ```python
    # Snippet from specs.py
    from pydantic import BaseModel, Field
    from typing import Literal, Union, List

    class BaseSelectorSpec(BaseModel):
        type: str
        negate: bool = False
        class Config: extra = 'forbid'

    class NameSelectorSpec(BaseSelectorSpec):
        type: Literal["name"]
        value: str

    # ... all other spec models ...

    SelectorSpec = Union[NameSelectorSpec, ..., "AndSelectorSpec"]
    ```

3.  **Create `selectors.py`:** Create `PyNast/NastFlow/core/selectors/selectors.py`.
4.  **Implement `ColumnSelector` Strategies:** Define the executable classes that operate on a pandas Index.

    ```python
    # Snippet from selectors.py
    from abc import ABC, abstractmethod
    import pandas as pd

    class ColumnSelector(ABC):
        @abstractmethod
        def select(self, columns: pd.Index) -> pd.Index:
            pass

    class NameSelector(ColumnSelector):
        def __init__(self, name: str):
            self.name = name
        def select(self, columns: pd.Index) -> pd.Index:
            return columns[columns == self.name]

    # ... all other selector classes ...
    ```

### Phase 3: Create the DSL Parser - The Factory

1.  **Create `factory.py`:** Create `PyNast/NastFlow/core/selectors/factory.py`.
2.  **Implement `SelectorFactory`:** This class will translate validated `SelectorSpec` objects into executable `ColumnSelector` objects.

    ```python
    # Snippet from factory.py
    from . import specs
    from . import selectors

    class SelectorFactory:
        def create_selector(self, spec: specs.BaseSelectorSpec) -> selectors.ColumnSelector:
            if spec.type == 'name':
                selector = selectors.NameSelector(spec.value)
            # ... other type mappings ...
            elif spec.type == 'and':
                sub_selectors = [self.create_selector(s) for s in spec.selectors]
                selector = selectors.AndSelector(sub_selectors)
            else:
                raise ValueError(f"Unknown selector type: {spec.type}")

            if spec.negate:
                return selectors.NotSelector(selector)
            return selector
    ```

### Phase 4: Integrate the Selector into the `ColumnStrMethodAccessor`

1.  **Refactor `ColumnStrMethodAccessor`:** Modify `PyNast/NastFlow/operations/column_string.py`.
2.  **Remove `_get_selection_mask`:** The old selection logic will be removed.
3.  **Update `process_operation_group`:** This method will now use the factory to process the `select` configuration.

    *   Instantiate the `SelectorFactory`.
    *   Validate the `select` part of the group against `SelectorSpec` (potentially using Pydantic's `parse_obj_as`).
    *   Call `factory.create_selector(...)` to get a `ColumnSelector` object.

    ```python
    # Snippet from column_string.py in process_operation_group method
    from ..core.selectors.factory import SelectorFactory
    from ..core.selectors.specs import SelectorSpec
    from pydantic import parse_obj_as

    # ... inside process_operation_group ...
    selection_dsl = group.get("select", "all")
    if selection_dsl == 'all':
        selection_dsl = {'type': 'names', 'values': self._mutated_columns.to_list()}

    # 1. Validate DSL against Pydantic Spec
    spec = parse_obj_as(SelectorSpec, selection_dsl)

    # 2. Create executable selector from spec
    factory = SelectorFactory()
    selector = factory.create_selector(spec)

    # 3. Get the list of columns to operate on
    selected_columns_index = selector.select(self._mutated_columns)
    selection_mask = self._mutated_columns.isin(selected_columns_index)

    # ... rest of the logic uses this mask ...
    ```

---

## ✅ Task Checklist

*   ✅ 📝 **Phase 1:** Create `ColumnSelectorSchema.json`.
*   ✅ 🐍 **Phase 2:** Create `PyNast/NastFlow/core/selectors/specs.py` and implement all Pydantic `SelectorSpec` models.
*   ✅ 🐍 **Phase 2:** Create `PyNast/NastFlow/core/selectors/selectors.py` and implement all `ColumnSelector` strategy classes.
*   ✅ 🏭 **Phase 3:** Create `PyNast/NastFlow/core/selectors/factory.py` and implement the `SelectorFactory`.
*   ✅ 🔗 **Phase 4:** Refactor `ColumnStrMethodAccessor` in `column_string.py` to integrate and use the new factory.
*   ✅ 🧪 **Testing:** Add unit tests for the `SelectorFactory` and integration tests for the updated `ColumnNameStringHandler`.
