# Prototype JSON Schema: Declarative Chain for ColumnString Operations

This document defines the JSON Schema for the `parameters` field when using the `ColumnString` operation family with the `method: "chain"`. It introduces the concept of `operation_groups` to allow for persistent selection across multiple operations, addressing the verbosity issue identified in the previous analysis.

This schema is designed to be highly modular and explicitly depends on definitions within `dataProcessing/Schemas/ColumnStringSchema.json` for the detailed `kwargs` validation of individual operations.

---

```json
{
  "$id": "https://example.com/schemas/step.columnstring.chain_prototype.json",
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "ColumnString Chain Parameters Prototype",
  "description": "Defines the structured parameters for the 'chain' method of the ColumnStringHandler, enabling groups of operations on selected columns.",
  "type": "object",
  "properties": {
    "operations": {
      "type": "array",
      "description": "A list of operation groups, each with its own column selection and a sequence of operations to apply.",
      "items": { "$ref": "#/$defs/OperationGroup" },
      "minItems": 1
    }
  },
  "required": ["operations"],
  "additionalProperties": false,
  "$defs": {
    "OperationGroup": {
      "type": "object",
      "properties": {
        "select": {
          "description": "The columns to select for this group of operations. 'all' for all columns, or a list of specific column names.",
          "oneOf": [
            { "type": "string", "const": "all" },
            { "type": "array", "items": { "type": "string" }, "minItems": 1 }
          ]
        },
        "apply": {
          "type": "array",
          "description": "A list of individual string operations to apply sequentially to the selected columns within this group.",
          "items": { "$ref": "#/$defs/ApplyOperation" },
          "minItems": 1
        }
      },
      "required": ["select", "apply"],
      "additionalProperties": false
    },
    "ApplyOperation": {
      "type": "object",
      "properties": {
        "op": {
          "description": "The string operation to perform (e.g., 'lower', 'replace').",
          "type": "string",
          "enum": [
            "lower", "upper", "title", "capitalize", "swapcase",
            "strip", "lstrip", "rstrip",
            "replace",
            "slice",
            "pad",
            "zfill"
          ]
        },
        "kwargs": {
          "description": "Keyword arguments for the specified operation. Schema depends on 'op'.",
          "type": "object",
          "default": {}
        }
      },
      "required": ["op"],
      "additionalProperties": false,
      "allOf": [
        {
          "if": { "properties": { "op": { "const": "replace" } } },
          "then": { "properties": { "kwargs": { "$ref": "dataProcessing/Schemas/ColumnStringSchema.json#/$defs/ReplaceParameters" } } }
        },
        {
          "if": { "properties": { "op": { "const": "pad" } } },
          "then": { "properties": { "kwargs": { "$ref": "dataProcessing/Schemas/ColumnStringSchema.json#/$defs/PadParameters" } } }
        },
        {
          "if": { "properties": { "op": { "const": "slice" } } },
          "then": { "properties": { "kwargs": { "$ref": "dataProcessing/Schemas/ColumnStringSchema.json#/$defs/SliceParameters" } } }
        },
        {
          "if": { "properties": { "op": { "const": "zfill" } } },
          "then": { "properties": { "kwargs": { "$ref": "dataProcessing/Schemas/ColumnStringSchema.json#/$defs/ZfillParameters" } } }
        },
        {
          "if": { "properties": { "op": { "enum": ["strip", "lstrip", "rstrip"] } } },
          "then": { "properties": { "kwargs": { "$ref": "dataProcessing/Schemas/ColumnStringSchema.json#/$defs/StripParameters" } } }
        },
        {
          "if": { "properties": { "op": { "enum": ["lower", "upper", "title", "capitalize", "swapcase"] } } },
          "then": { "properties": { "kwargs": { "$ref": "dataProcessing/Schemas/ColumnStringSchema.json#/$defs/NoParameters" } } }
        }
      ]
    }
  }
}
```

---

### Key Design Notes:

*   **`$id`:** Provides a unique identifier for this schema.
*   **`operations` Array:** The top-level property, containing `OperationGroup` items.
*   **`OperationGroup`:** Each group defines a `select` (which columns are in scope for this group) and an `apply` array (the sequence of operations).
    *   `select`: Uses `oneOf` to allow either `"all"` or a `List[str]`.
*   **`ApplyOperation`:** Defines an individual string operation, with an `op` name and optional `kwargs`.
    *   `op`: Uses an `enum` of all allowed pandas `Index.str` methods.
    *   `kwargs`: Uses `allOf` with `if/then` conditions to dynamically validate `kwargs` based on the `op` name.
*   **External References (`$ref`):** All detailed parameter definitions (like `ReplaceParameters`, `PadParameters`, etc.) are pulled from `dataProcessing/Schemas/ColumnStringSchema.json`. This ensures:
    *   **Modularity:** The core parameter definitions are in one place.
    *   **Dependency:** This prototype explicitly depends on the main schema for its detailed validation rules.
    *   **Reusability:** If those parameter definitions change in `ColumnStringSchema.json`, this prototype automatically picks up those changes.

This schema provides a structured, declarative way to define complex column name transformations.