# Discussion: pandas `df.assign()` vs `df.eval()` and Agent Security

This report summarizes the capabilities and appropriate use cases for `pandas.DataFrame.assign()` and `pandas.DataFrame.eval()` (or `pandas.eval()`), especially in the context of creating derived columns. It also outlines critical security measures when an AI agent generates string expressions for evaluation.

---

## 1. pandas `df.assign()` vs `df.eval()`

Both `df.assign()` and `df.eval()` can create new columns, but they are optimized for different scenarios.

### 1.1. Cases Where `df.eval()` Excels (and can replace `df.assign` with lambda strings)

`df.eval()` is a fast and safe way to evaluate string expressions in pandas. It is recommended for situations where operations can be expressed concisely as a string.

*   **Benefits:**
    *   **Performance:** Faster and more memory-efficient for large DataFrames due to `numexpr` backend.
    *   **Safety:** Only parses a limited set of mathematical/boolean operations; does not execute arbitrary Python code.
    *   **Readability:** Can be more concise for simple column arithmetic.

*   **Use Cases:**
    1.  **Arithmetic and Mathematical Operations:** Any standard math operations (`+`, `-`, `*`, `/`, `**`) on numeric columns.
        *   *Example Expression:* `"price * quantity * (1.0 - discount)"`
    2.  **Comparisons and Boolean Logic:** Creating boolean columns based on comparisons (`>`, `<`, `==`) and logical operators (`and`, `or`, `not`).
        *   *Example Expression:* `"(revenue > 100000 and profit > 25000) or is_priority_customer"`
    3.  **Accessing Local Python Variables:** Use the `@` prefix to inject local Python variables into the expression's scope.
        *   *Example Expression:* `f"revenue > @min_revenue_threshold"`
    4.  **Supported Mathematical Function Calls:** `log`, `exp`, `sin`, `cos`, etc., as supported by `numexpr`.
        *   *Example Expression:* `"log(revenue)"`

### 1.2. Cases Where `df.assign()` is Necessary (or Better)

`df.assign()` is more flexible for non-string-based logic or when the new column's data is already prepared.

*   **Use Cases:**
    1.  **Assigning a Pre-computed Series, Array, or List:** When the new column's data is already computed outside the DataFrame context.
        *   *Example:* `df.assign(new_col=my_precomputed_series)`
    2.  **Using Complex Functions Not Supported by `eval()`:** Any logic that requires custom Python functions, most string accessor (`.str`) methods, or complex date/time (`.dt`) accessor manipulations.
        *   *Example (String Ops):* `df.assign(initials=lambda df: df['first_name'].str[0] + df['last_name'].str[0])`
        *   *Example (Date Ops):* `df.assign(days_since_event=lambda df: (pd.to_datetime('today') - df['event_date']).dt.days)`
    3.  **Complex Conditional Logic:** While `np.where` works well inside `df.assign`, `df.eval` does not support traditional `if/else`.
        *   *Example:* `df.assign(status=lambda df: np.where(df['value'] > 100, 'High', 'Low'))`

### 1.3. Cases Requiring Different Strategies (Schema-Altering Operations)

These operations fundamentally change the DataFrame's structure (number of rows/columns) and are outside the scope of direct `assign` or `eval`.

*   **Splitting a Column:** Converting one column into multiple new columns.
    *   *Strategy:* `df[['new_col1', 'new_col2']] = df['original_col'].str.split('_', expand=True)`
*   **Merging Columns (to single column):** While string concatenation can be done in `assign/eval`, complex merging might involve more direct column manipulation.
    *   *Strategy:* Often done with `df.assign` using string concatenation (e.g., `col_a + '_' + col_b`), or more advanced custom functions within `df.apply`.

---

## 2. Security Measures for Evaluating Agent-Generated Strings

When an AI agent generates strings to be evaluated, particularly if they are to be executed as part of a data pipeline, robust security measures are absolutely essential. The core principle is **"Distrust by Default."**

### 2.1. Layer 1: Strict Prompt Engineering and Guardrails

This is the initial defense, preventing the agent from generating dangerous strings in the first place.

*   **Constrained Output Format:** Explicitly instruct the agent to *only* generate valid `df.eval()` expressions (e.g., column names, arithmetic/comparison operators, `@` for local variables). Forbid any other Python keywords or constructs.
*   **Clear Deny-List in Prompt:** Tell the agent it is forbidden from outputting keywords like `import`, `exec`, `eval`, `open`, `os`, `sys`, `subprocess`, `shutil`, `lambda`, `def`, `class`, `__`, or `.` (to prevent arbitrary method access).
*   **Few-Shot Examples:** Provide numerous examples of safe and unsafe expressions to train the agent on the desired output format.

### 2.2. Layer 2: Pre-Execution Validation and Sanitization (Code-level checks)

Before execution, every agent-generated string must be programmatically validated.

*   **Deny-List Keyword/Pattern Matching:** Use regular expressions to scan the generated string for dangerous keywords from the deny-list (`import`, `os.`, `sys.`, `lambda`, `def`, `exec`, `eval`, `subprocess`, `open`, `__`). If found, reject the input.
*   **Allow-List for Functions:** If any function calls are permitted (e.g., `log()`, `sin()`), maintain a strict allow-list. Parse the string to ensure only approved functions are called.
*   **Variable Injection Control:** Ensure the agent can only reference local variables via the `@` prefix for `df.eval()`, and that your system controls the `local_dict` to prevent access to unintended Python objects.

### 2.3. Layer 3: Safe and Sandboxed Execution Environment

This is the most critical technical layer, choosing the right evaluation mechanism.

*   **Use `pandas.DataFrame.eval()`:** This is the primary safe mechanism. `df.eval()` is specifically designed to evaluate string expressions on DataFrame columns safely. It uses `numexpr` by default, which is a C-based parser that does not execute arbitrary Python code.
    *   *Example:* `df.eval(f"new_col = {agent_generated_expression}", engine='numexpr', inplace=True)`
*   **Avoid Python's Built-in `eval()`:** Never use Python's native `eval()` with agent-generated strings, as it executes arbitrary Python code and is a massive security hole.

### 2.4. Layer 4: Resource and Error Monitoring

Even safe expressions can cause performance or stability issues.

*   **Timeouts:** Execute the evaluation in a separate process or thread with a strict timeout. Kill the process if it exceeds the time limit.
*   **Memory Monitoring:** Monitor memory consumption. An agent could inadvertently generate an expression that creates massive intermediate results.
*   **Structured Error Handling:** Implement robust `try...except` blocks around `df.eval()` calls to catch and gracefully handle `pandas` or `numexpr` exceptions, providing informative feedback without crashing the system.

By implementing these multi-layered security controls, an agentic system can leverage the power of dynamic expression evaluation in pandas while effectively mitigating the associated security risks.
---

## 3. Summary Table: `df.eval()` vs. `df.assign()`

| Operation Type | Use `df.eval()` | Use `df.assign()` | Use Other Strategy |
| :--- | :--- | :--- | :--- |
| **Arithmetic / Math** | **Yes (Best)** `new = col_a + col_b` | Yes, with `lambda` | |
| **Comparisons / Boolean** | **Yes (Best)** `is_high = col_a > 100` | Yes, with `lambda` | |
| **Simple String Operations** | No | **Yes (Best)** `initial = lambda df: ...` | |
| **Complex Date Operations**| No | **Yes (Best)** `days = lambda df: ...` | |
| **Conditional (if/else)** | No | Yes, with `np.where` | **`np.where` (Best)** |
| **Assigning a Literal** | Yes | **Yes (Best/Clearer)** | |
| **Assigning Array/Series**| No | **Yes (Only Way)** | |
| **Splitting a Column** | No | No | **`.str.split(expand=True)`** |
| **Merging Columns (str)** | Yes, `c = a + '_' + b` | **Yes (Best for complex)** | |