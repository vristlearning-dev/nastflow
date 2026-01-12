# Guide: PipelineStep Structure for ColumnNameStringHandler

Designing the `PipelineStep` is key to making the `ColumnNameStringHandler` usable within a larger automation workflow. A `PipelineStep` is essentially a serializable, declarative JSON or dictionary object that defines an operation to be performed.

Based on the `ColumnNameStringHandler.execute` method's signature and logic, here is the ideal structure for its `PipelineStep`:

### `PipelineStep` Structure for `ColumnNameStringHandler`

```json
{
  "name": "Clean Up Column Names",
  "handler": "column_name_string",
  "method": "chain",
  "params": {
    "operations": [
      {
        "select": {
          "type": "regex_contains",
          "pattern": "_unnamed"
        },
        "apply": [
          { "op": "strip" }
        ]
      },
      {
        "select": {
          "type": "all"
        },
        "apply": [
          { "op": "lower" },
          { 
            "op": "replace",
            "kwargs": {
              "pat": " ",
              "repl": "_"
            }
          }
        ]
      }
    ]
  }
}
```

### Breakdown of the Structure

1.  **`name`**: `(string, optional)`
    *   **Purpose:** A human-readable name for the step, used for logging, debugging, and providing context in a UI.
    *   **Example:** `"Clean Up Column Names"`, `"Standardize Sales Column Headers"`

2.  **`handler`**: `(string, required)`
    *   **Purpose:** This is the **unique key** that the pipeline engine uses to look up the correct `IPipelineOperation` handler in its registry. For our `ColumnNameStringHandler`, we would register it under a simple, descriptive key.
    *   **Value:** `"column_name_string"` is a good convention. This tells the engine to instantiate `ColumnNameStringHandler` and call its `execute` method.

3.  **`method`**: `(string, required)`
    *   **Purpose:** Specifies which method on the handler to invoke.
    *   **Value:** For `ColumnNameStringHandler`, this **must be `"chain"`**. The handler's `execute` method explicitly checks for this and will raise a `ValueError` for any other value.

4.  **`params`**: `(object, required)`
    *   **Purpose:** A dictionary containing all the parameters needed by the handler's `execute` method. This gets passed directly as the `params` argument.
    *   **`operations`**: `(array[object], required)`
        *   This is the core of the `PipelineStep`. It's a list of "operation groups". Each group is a dictionary that specifies *what* to select and *how* to transform it.
        *   **`select`**: `(object, required)`: This is the **Declarative Selector DSL**. It defines the criteria for selecting which column names to operate on. The `type` key is mandatory, and other keys depend on the type (e.g., `value`, `pattern`, `selectors`).
        *   **`apply`**: `(array[object], required)`: This is a list of string operations to apply sequentially to the columns identified by the `select` block.
            *   **`op`**: `(string, required)`: The name of the pandas `.str` method to call (e.g., `"lower"`, `"strip"`, `"replace"`). Must be one of the methods listed in `ColumnNameStringHandler.COLUMN_NAME_OPS`.
            *   **`kwargs`**: `(object, optional)`: A dictionary of keyword arguments to pass to the string method. This is essential for operations like `replace` (which needs `pat` and `repl`) or `slice` (which needs `start` and `stop`).

### How the Pipeline Engine Would Use This

1.  The engine reads this `PipelineStep` JSON/dict.
2.  It sees `handler: "column_name_string"` and looks up `ColumnNameStringHandler` in its handler registry.
3.  It instantiates the handler: `handler = ColumnNameStringHandler()`.
4.  It calls the `execute` method, passing the current DataFrame and the step's attributes:
    ```python
    # df is the DataFrame from the previous step
    new_df = handler.execute(
        dataframe=df,
        method="chain",      # from step["method"]
        params={...}         # from step["params"]
    )
    ```
5.  The `new_df` with the transformed column names becomes the input for the next step in the pipeline.
