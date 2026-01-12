# Guide: ColumnIndexHandler Usage

The `ColumnIndexHandler` is an `IPipelineOperation` designed to manipulate the structural aspects of a pandas DataFrame's index and columns. It provides a declarative way to perform operations that fundamentally alter the DataFrame's schema by promoting columns to the index, resetting the index to columns, renaming axis names, or transposing the entire DataFrame.

### Handler Registration

The `ColumnIndexHandler` is typically registered under the key `"column_index"` in the pipeline's handler registry.

### PipelineStep Structure

A `PipelineStep` utilizing the `ColumnIndexHandler` will have the following general structure:

```json
{
  "name": "Descriptive Name for Step",
  "handler": "column_index",
  "method": "[method_name]",
  "params": {
    // Parameters specific to the chosen method
  }
}
```

### Supported Methods and Examples

Here are the methods supported by `ColumnIndexHandler`, along with examples of their `PipelineStep` JSON structure.

#### 1. `set_index`

*   **Description:** Promotes one or more columns to become the new DataFrame index.
*   **Key Parameters:** `keys` (column label or list of labels), `drop` (boolean, whether to delete columns used for index), `append` (boolean, whether to append to existing index).
*   **Example `PipelineStep`:**
    ```json
    {
      "name": "Set 'customer_id' as DataFrame Index",
      "handler": "column_index",
      "method": "set_index",
      "params": {
        "keys": "customer_id",
        "drop": true,
        "append": false
      }
    }
    ```

#### 2. `reset_index`

*   **Description:** Resets the index to the default integer index, moving the current index to one or more columns.
*   **Key Parameters:** `level` (int, str, or list, levels to remove from index), `drop` (boolean, whether to discard the index entirely), `col_level` (int or str, for MultiIndex columns).
*   **Example `PipelineStep`:**
    ```json
    {
      "name": "Reset DataFrame Index to Column",
      "handler": "column_index",
      "method": "reset_index",
      "params": {
        "drop": false,
        "level": ["date_level", "time_level"]
      }
    }
    ```

#### 3. `rename_axis`

*   **Description:** Renames the name of the index or columns axis. This is different from `rename` which renames individual labels.
*   **Key Parameters:** `mapper` (string or dict, new name or mapping for levels), `axis` (string or int, "index" or 0, "columns" or 1).
*   **Example `PipelineStep` (Renaming index axis):**
    ```json
    {
      "name": "Rename Index Axis to 'Timepoint'",
      "handler": "column_index",
      "method": "rename_axis",
      "params": {
        "mapper": "Timepoint",
        "axis": "index"
      }
    }
    ```
*   **Example `PipelineStep` (Renaming columns axis):**
    ```json
    {
      "name": "Rename Columns Axis to 'Metrics Data'",
      "handler": "column_index",
      "method": "rename_axis",
      "params": {
        "mapper": "Metrics Data",
        "axis": "columns"
      }
    }
    ```

#### 4. `transpose`

*   **Description:** Swaps the rows and columns of the DataFrame.
*   **Key Parameters:** None. This method takes no parameters.
*   **Example `PipelineStep`:**
    ```json
    {
      "name": "Transpose Entire DataFrame",
      "handler": "column_index",
      "method": "transpose",
      "params": {}
    }
    ```

#### 5. `add_prefix`

*   **Description:** Adds a string prefix to the beginning of all column labels.
*   **Key Parameters:** `prefix` (string).
*   **Example `PipelineStep`:**
    ```json
    {
      "name": "Add 'raw_' prefix to all columns",
      "handler": "column_index",
      "method": "add_prefix",
      "params": {
        "prefix": "raw_"
      }
    }
    ```

#### 6. `add_suffix`

*   **Description:** Adds a string suffix to the end of all column labels.
*   **Key Parameters:** `suffix` (string).
*   **Example `PipelineStep`:**
    ```json
    {
      "name": "Add '_v2' suffix to all columns",
      "handler": "column_index",
      "method": "add_suffix",
      "params": {
        "suffix": "_v2"
      }
    }
    ```
