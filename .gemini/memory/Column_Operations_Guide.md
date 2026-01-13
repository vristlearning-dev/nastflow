# NastFlow Guide: Column & Index Operations

*   **Status:** `DRAFT`
*   **Version:** `1.0`
*   **Purpose:** This is a focused guide detailing the operation families responsible for manipulating DataFrame column names and indices. It explains how to use the Column Selector DSL and which families and methods apply to which part of the DataFrame.

---

## 1. The Column Selector DSL (A Reusable Utility)

Before diving into the operation families, it's crucial to understand the **Column Selector DSL (Domain-Specific Language)**. This is not a pipeline step itself, but a powerful mini-language used inside other steps to declaratively select which columns an operation should apply to.

*   **Schema:** `dataProcessing/Schemas/prototypes/ColumnSelectorSchema.json`
*   **Purpose:** The DSL allows you to build a JSON object that defines a set of rules for choosing columns. Instead of just providing a static list of names, you can select columns dynamically.
*   **How to Use:** The `selection_dsl` property (or `select` within `ColumnString`) expects a JSON object conforming to this schema.

### 1.1. Atomic Selectors

These selectors target columns based on a single criterion.

#### `name`
*   **Description:** Selects a single column by its exact name, or the special value "all" to select all columns.
*   **JSON Example (single):**
    ```json
    { "type": "name", "value": "customer_id" }
    ```
*   **JSON Example (all):**
    ```json
    { "type": "name", "value": "all" }
    ```

#### `names`
*   **Description:** Selects multiple columns by their exact names.
*   **JSON Example:**
    ```json
    { "type": "names", "values": ["first_name", "last_name", "email"] }
    ```

#### `position`
*   **Description:** Selects columns by their integer position (0-based index) or a slice.
*   **JSON Example (single):**
    ```json
    { "type": "position", "value": 0 } // Selects the first column
    ```
*   **JSON Example (slice):**
    ```json
    { "type": "position", "start": 1, "stop": 3 } // Selects columns at index 1 and 2
    ```

#### `regex_contains`
*   **Description:** Selects columns where the name contains a match for the given regular expression.
*   **JSON Example:**
    ```json
    { "type": "regex_contains", "pattern": "_id$", "case_sensitive": false } // Selects columns ending in '_id' (case-insensitive)
    ```

#### `regex_match`
*   **Description:** Selects columns where the regex pattern matches from the *start* of the column name.
*   **JSON Example:**
    ```json
    { "type": "regex_match", "pattern": "^sum_", "case_sensitive": true } // Selects columns starting with 'sum_'
    ```

#### `regex_fullmatch`
*   **Description:** Selects columns where the regex pattern matches the *entire* column name.
*   **JSON Example:**
    ```json
    { "type": "regex_fullmatch", "pattern": "^[A-Z]{3}_[0-9]{4}$" } // Selects columns like 'ABC_1234'
    ```

#### `starts_with`
*   **Description:** Selects columns whose names begin with the specified string.
*   **JSON Example:**
    ```json
    { "type": "starts_with", "value": "temp_", "case_sensitive": false }
    ```

#### `ends_with`
*   **Description:** Selects columns whose names end with the specified string.
*   **JSON Example:**
    ```json
    { "type": "ends_with", "value": "_final" }
    ```

#### `equals`
*   **Description:** Selects a column whose name exactly matches the specified string. (Similar to `name` but strictly for single column exact match).
*   **JSON Example:**
    ```json
    { "type": "equals", "value": "ProductID" }
    ```

### 1.2. Combinator Selectors

These selectors combine other selectors using logical operations.

#### `and`
*   **Description:** Selects columns that match *all* of the provided sub-selectors.
*   **JSON Example:**
    ```json
    {
      "type": "and",
      "selectors": [
        { "type": "starts_with", "value": "sales_" },
        { "type": "regex_contains", "pattern": "_202[0-9]$" }
      ]
    }
    ```

#### `or`
*   **Description:** Selects columns that match *any* of the provided sub-selectors.
*   **JSON Example:**
    ```json
    {
      "type": "or",
      "selectors": [
        { "type": "name", "value": "product_id" },
        { "type": "name", "value": "item_id" }
      ]
    }
    ```

#### `not`
*   **Description:** Selects columns that *do not* match the provided sub-selector.
*   **JSON Example:**
    ```json
    {
      "type": "not",
      "selector": { "type": "name", "value": "id_column" }
    }
    ```

### 1.3. Negation (`negate`)
*   **Description:** Any selector (atomic or combinator) can have an optional `"negate": true` property. If set to `true`, the result of that selector will be inverted.
*   **JSON Example:**
    ```json
    { "type": "name", "value": "all", "negate": true } // Selects all columns EXCEPT "all" (i.e., no columns matched by "all")
    ```
    *(Note: For "all", `negate: true` means selecting no columns if "all" is intended to match the literal string "all". For other selectors, it means selecting columns that DON'T match the criteria).*

---

## 2. Column Affix Operations

This family is used to add or remove prefixes and suffixes from column names. It is the primary way to handle bulk renaming of this type.

*   **Operation Family Name:** `ColumnAffix`
*   **Schema:** `dataProcessing/Schemas/ColumnAffixHandlerSchema.json`
*   **Key Feature:** Every method in this family uses the **Column Selector DSL** via the `selection_dsl` parameter to determine which columns to modify.

**Example Pipeline Step:**
```json
{
  "name": "Add Prefix to Date Columns",
  "operation_family": "ColumnAffix",
  "method": "add_prefix",
  "parameters": {
    "prefix": "raw_",
    "selection_dsl": {
      "type": "regex_contains",
      "pattern": "date"
    }
  }
}
```

| Method          | Description                             | Common Use Case                               | Input dtype | Output dtype |
| :-------------- | :-------------------------------------- | :-------------------------------------------- | :---------- | :----------- |
| `add_prefix`    | Adds a prefix to selected column names. | "Add `_DEPRECATED` to all columns ending in `_v1`." | `DataFrame` | `DataFrame`  |
| `add_suffix`    | Adds a suffix to selected column names. | "Add `_USD` to all columns that are currency types." | `DataFrame` | `DataFrame`  |
| `remove_prefix` | Removes a prefix from selected columns. | "Clean up all columns that start with `temp_`."   | `DataFrame` | `DataFrame`  |
| `remove_suffix` | Removes a suffix from selected columns. | "Normalize columns by removing a `_final` suffix." | `DataFrame` | `DataFrame`  |

---

## 3. Column String Operations

This family is used to perform a sequence of complex, chained string manipulations on column names.

*   **Operation Family Name:** `ColumnString`
*   **Schema:** `dataProcessing/Schemas/ColumnStringSchema.json`
*   **Key Feature:** This family has only one method, `chain`. The power comes from its parameters, which allow you to define groups of operations, each with its own column selection using the **Column Selector DSL**.

#### Method: `chain`

The `chain` method's `parameters` object contains an `operations` array. Each item in the array is a group with two parts:
1.  **`select`**: A **Column Selector DSL** object that defines which columns this group will affect.
2.  **`apply`**: An array of string operations to apply sequentially to the selected columns.

**Available `apply` Operations (`op`):**

| Method       | Description                             | Use Case                          | Input dtype | Output dtype |
| :----------- | :-------------------------------------- | :-------------------------------- | :---------- | :----------- |
| `lower`      | Converts strings to lowercase.          | "User_Name" -> "user_name"        | `string`    | `string`     |
| `upper`      | Converts strings to uppercase.          | "User_Name" -> "USER_NAME"        | `string`    | `string`     |
| `capitalize` | Capitalizes the first character.        | "user name" -> "User name"        | `string`    | `string`     |
| `title`      | Title-cases each word in the string.    | "user name" -> "User Name"        | `string`    | `string`     |
| `swapcase`   | Swaps the case of all characters.       | "UserName" -> "uSERnAME"          | `string`    | `string`     |
| `strip`      | Removes leading and trailing whitespace.| "  user  " -> "user"              | `string`    | `string`     |
| `lstrip`     | Removes leading whitespace.             | "  user  " -> "user  "            | `string`    | `string`     |
| `rstrip`     | Removes trailing whitespace.            | "  user  " -> "  user"            | `string`    | `string`     |
| `replace`    | Replaces a specified substring/pattern. | "user-name" -> "user_name"        | `string`    | `string`     |
| `slice`      | Slices a substring from each string.    | "username" -> "user"              | `string`    | `string`     |
| `pad`        | Pads strings to a specified width.      | "id" -> "  id"                    | `string`    | `string`     |
| `zfill`      | Pads numeric strings with leading zeros.| "123" -> "00123"                  | `string`    | `string`     |

**Detailed Example Pipeline Step (`chain` method):**
```json
{
  "name": "Clean and Standardize Specific Columns",
  "operation_family": "ColumnString",
  "method": "chain",
  "parameters": {
    "operations": [
      {
        "description": "General cleaning: strip whitespace and convert to lowercase for ALL columns",
        "select": {
          "type": "name",
          "value": "all"
        },
        "apply": [
          { "op": "strip" },
          { "op": "lower" }
        ]
      },
      {
        "description": "Specific cleaning: replace non-alphanumeric characters with underscore for columns containing 'id'",
        "select": {
          "type": "regex_contains",
          "pattern": "id",
          "case_sensitive": false
        },
        "apply": [
          { "op": "replace", "kwargs": { "pat": "[^a-z0-9_]", "repl": "_", "regex": true } },
          { "op": "replace", "kwargs": { "pat": "__+", "repl": "_", "regex": true } },
          { "op": "strip", "kwargs": { "to_strip": "_" } }
        ]
      }
    ]
  }
}
```

---

## 4. Column Index Operations

This family is used to manipulate the DataFrame's index or perform simple, non-DSL-based column transformations.

*   **Operation Family Name:** `ColumnIndex`
*   **Schema:** `dataProcessing/Schemas/ColumnIndexSchema.json`
*   **Key Feature:** These methods **do not** use the Column Selector DSL. They operate based on explicit parameters like column names or axes.

**Example Pipeline Step:**
```json
{
  "name": "Set Customer ID as Index",
  "operation_family": "ColumnIndex",
  "method": "set_index",
  "parameters": {
    "keys": "customer_id",
    "drop": true,
    "inplace": false
  }
}
```

| Method        | Description                                       | Common Use Case                                   | Input dtype | Output dtype |
| :------------ | :------------------------------------------------ | :------------------------------------------------ | :---------- | :----------- |
| `set_index`   | Sets one or more existing columns as the DataFrame index. | "Make the 'customer_id' column the primary index." | `DataFrame` | `DataFrame`  |
| `reset_index` | Resets the index to the default integer index.      | "Turn the current index back into a regular column." | `DataFrame` | `DataFrame`  |
| `rename_axis` | Sets the name of the index or columns axis.        | "Name the main index 'Time' in a time-series."    | `DataFrame` | `DataFrame`  |
| `transpose`   | Transposes the DataFrame (swaps rows and columns).  | "Flip the data to view records as columns."       | `DataFrame` | `DataFrame`  |
