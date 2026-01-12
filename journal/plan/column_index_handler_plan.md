# Multi-Phase Plan: Implementing `ColumnIndexHandler`

This document outlines a comprehensive, multi-phase plan to implement the `ColumnIndexHandler`, from initial creation to final registration, following a Test-Driven Development (TDD) approach to ensure quality and correctness at each step.

---

### **Phase 1: Core Logic and Unit Testing**

**Goal:** Create the `ColumnIndexHandler` class and validate its core functionality with isolated unit tests.

1.  **Create Test Scaffolding (TDD):**
    *   Create a new test file: `PyNast/NastFlow/tests/test_column_index.py`.
    *   Inside, define a `TestColumnIndexHandler` class.
    *   Add a `pytest.fixture` to provide a sample DataFrame with a predictable structure for testing.

2.  **Write Initial Failing Tests:**
    *   **Test `set_index`:** Write a test that attempts to use `ColumnIndexHandler` to set a column as the index. The test will initially fail because the class doesn't exist.
        *   It will define a `PipelineStep`-like `params` dictionary (e.g., `{"keys": "column_A"}`).
        *   It will call `handler.execute(df, method="set_index", params=...)`.
        *   It will assert that the resulting DataFrame's index is named `column_A` and that `column_A` is no longer in `df.columns`.
    *   **Test `reset_index`:** Write a similar failing test that calls `handler.execute(df, method="reset_index", ...)` and asserts the index is reset and the old index is now a column.

3.  **Implement the Handler Class:**
    *   Create the new operation file: `PyNast/NastFlow/operations/column_index.py`.
    *   Define the class `ColumnIndexHandler(IPipelineOperation)`.
    *   Implement the `execute` method with a dictionary mapping supported method names to the actual pandas methods (e.g., `"set_index": pd.DataFrame.set_index`).
    *   The `execute` method will look up the `method` string, retrieve the corresponding pandas function, and call it on the input DataFrame with the provided `params`.

4.  **Expand and Iterate:**
    *   Implement the logic for `set_index` and `reset_index` until the initial tests pass.
    *   Add new tests for the remaining methods: **`.rename_axis()`** and **`.transpose()`**.
    *   Add tests for all expected error conditions:
        *   An unsupported `method` is passed.
        *   The input `dataframe` is `None`.
        *   Passing invalid `params` are provided (e.g., trying to set a non-existent column as the index).
    *   Refine the `execute` method until all tests for all methods and error conditions pass.

---

### **Phase 2: Schema Definition and Documentation**

**Goal:** Formally define the `PipelineStep` structure for this handler and document its usage.

1.  **Create JSON Schema:**
    *   Create a new schema file: `dataProcessing/Schemas/ColumnIndexSchema.json`.
    *   This schema will define the valid structure of a `PipelineStep` using this handler. It will enforce:
        *   `handler`: must be the string `"column_index"`.
        *   `method`: must be an enum of `["set_index", "reset_index", "rename_axis", "transpose"]`.
        *   `params`: will be an object, as its structure depends on the chosen `method`.

2.  **Create User Guide:**
    *   Create a new documentation file: `journal/docs/guides/column_index_handler_guide.md`.
    *   This guide will explain the purpose of the `ColumnIndexHandler`.
    *   For each supported method, it will provide:
        *   A brief description of what it does.
        *   A complete and clear example of its `PipelineStep` JSON structure.

---

### **Phase 3: Registration and Integration**

**Goal:** Make the pipeline engine aware of the new handler and ensure it works within a simulated pipeline.

1.  **Register the Handler:**
    *   Locate the application's central handler registry (e.g., in a file like `PyNast/NastFlow/core/registry.py`).
    *   Import the `ColumnIndexHandler` class into this file.
    *   Add an entry to the registry dictionary, mapping the string key `"column_index"` to the `ColumnIndexHandler` class.

2.  **Write End-to-End Integration Test (Recommended):**
    *   In a relevant integration test file (or `test_column_index.py`), create a test that simulates a multi-step pipeline.
    *   Define a list of `PipelineStep` dictionaries, with at least one step using `handler: "column_index"`.
    *   Pass this list to the pipeline engine's main execution function.
    *   Assert that the final DataFrame produced by the entire pipeline is correct, proving that the `ColumnIndexHandler` was successfully registered and executed in the correct sequence.

---

### Task Todo List

I will now create the initial todo list for Phase 1.

*   **Description:** Create test file: `PyNast/NastFlow/tests/test_column_index.py`
    *   **Status:** pending
*   **Description:** Write initial failing test for `.set_index()` in `test_column_index.py`
    *   **Status:** pending
*   **Description:** Write initial failing test for `.reset_index()` in `test_column_index.py`
    *   **Status:** pending
*   **Description:** Create handler file: `PyNast/NastFlow/operations/column_index.py`
    *   **Status:** pending
*   **Description:** Implement minimal `ColumnIndexHandler` class and `execute` method to make first tests pass.
    *   **Status:** pending
