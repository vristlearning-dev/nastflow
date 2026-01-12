# Guide: Column Affix Handlers Usage (add_prefix, add_suffix, remove_prefix, remove_suffix)

This guide details the usage of the new independent handler functions designed to add or remove prefixes and suffixes from *selected* column names in a pandas DataFrame. These handlers leverage the `ColumnSelector` DSL to provide granular control over which columns are modified.

### Overview

These four functions provide atomic operations for column name modification:
*   `add_prefix_handler`: Adds a specified string to the beginning of selected column names.
*   `add_suffix_handler`: Adds a specified string to the end of selected column names.
*   `remove_prefix_handler`: Removes a specified string from the beginning of selected column names.
*   `remove_suffix_handler`: Removes a specified string from the end of selected column names.

Each function takes a `dataframe`, the `prefix`/`suffix` string, and a `selection_dsl` (Declarative Selector Language) to define the target columns.

### PipelineStep Structure

A `PipelineStep` utilizing these handlers will have the following general structure:

```json
{
  "name": "Descriptive Name for Step",
  "handler": "[handler_name]",
  "params": {
    "[prefix_or_suffix_key]": "your_string",
    "selection_dsl": {
      // Your ColumnSelector DSL here
    }
  }
}
```

*   **`handler`**: The registered name of the specific affix handler (e.g., `"add_prefix"`, `"remove_suffix"`).
*   **`params`**: Contains the `prefix` or `suffix` string and the `selection_dsl`.

### Supported Handlers and Examples

#### 1. `add_prefix_handler`

*   **Description:** Adds a string to the beginning of column names matching the `selection_dsl`.
*   **Key Parameters:** `prefix` (string, the value to add), `selection_dsl` (object, the selector configuration).
*   **Example `PipelineStep` (Add "new_" prefix to columns starting with "value"):**
    ```json
    {
      "name": "Add 'new_' prefix to value columns",
      "handler": "add_prefix",
      "params": {
        "prefix": "new_",
        "selection_dsl": {
          "type": "starts_with",
          "value": "value"
        }
      }
    }
    ```

#### 2. `add_suffix_handler`

*   **Description:** Adds a string to the end of column names matching the `selection_dsl`.
*   **Key Parameters:** `suffix` (string, the value to add), `selection_dsl` (object, the selector configuration).
*   **Example `PipelineStep` (Add "_v2" suffix to all columns):**
    ```json
    {
      "name": "Add '_v2' suffix to all columns",
      "handler": "add_suffix",
      "params": {
        "suffix": "_v2",
        "selection_dsl": {
          "type": "all"
        }
      }
    }
    ```

#### 3. `remove_prefix_handler`

*   **Description:** Removes a specified string from the beginning of column names matching the `selection_dsl`.
*   **Key Parameters:** `prefix` (string, the value to remove), `selection_dsl` (object, the selector configuration).
*   **Example `PipelineStep` (Remove "old_" prefix from specific columns):**
    ```json
    {
      "name": "Remove 'old_' prefix from legacy columns",
      "handler": "remove_prefix",
      "params": {
        "prefix": "old_",
        "selection_dsl": {
          "type": "names",
          "values": ["old_data", "old_id"]
        }
      }
    }
    ```

#### 4. `remove_suffix_handler`

*   **Description:** Removes a specified string from the end of column names matching the `selection_dsl`.
*   **Key Parameters:** `suffix` (string, the value to remove), `selection_dsl` (object, the selector configuration).
*   **Example `PipelineStep` (Remove "_tmp" suffix from all columns):**
    ```json
    {
      "name": "Remove '_tmp' suffix from temporary columns",
      "handler": "remove_suffix",
      "params": {
        "suffix": "_tmp",
        "selection_dsl": {
          "type": "ends_with",
          "value": "_tmp"
        }
      }
    }
    ```
