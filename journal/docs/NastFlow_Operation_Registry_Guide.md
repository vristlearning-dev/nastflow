# NastFlow Operation Registry Guide

**Status:** Live Draft
**Last Updated:** 10 January 2026

## 1. Overview
This document is the **Canonical Reference** for all available operations in the NastFlow engine. It bridges the gap between the Declarative Schemas (JSON) and the Executable Runtime (Python).

**Target Audience:**
*   **Users/Developers:** To know which methods are available for building pipelines.
*   **AI Agents:** To infer correct method usage, inputs, and outputs when generating `PipelineStep` configurations.

## 2. Protocol for Generating Pipeline Steps
To ensure deterministic execution, every `PipelineStep` must be constructed using the following rules:

1.  **Select Family & Method:** Choose a valid pair from the tables below.
2.  **Verify Status:** Only use methods marked as **Available**.
3.  **Consult Schema:** Use the linked JSON Schema to determine the exact `parameters` structure.
4.  **Construct JSON:**
    ```json
    {
      "step_id": "unique_id",
      "operation_family": "FamilyName",
      "method": "method_name",
      "parameters": { ... }
    }
    ```

---

## 3. Operation Families

### 3.1. DataIO (Input/Output)
**Schema:** `dataProcessing/Schemas/DataIOSchema.json`

**Purpose & Architecture:**
The **DataIO** family serves as the gateway to the NastFlow pipeline, managing all ingress and egress operations. It is responsible for bridging the boundary between the internal, in-memory DataFrame state and external storage systems (files, object stores, databases, APIs). Unlike other families that operate purely on data transformation, DataIO handles serialization, deserialization, compression, encoding, and format-specific parsing. In a typical pipeline architecture, a DataIO "Reader" is the Source (Step 0), and a "Writer" is the Sink (Final Step). These handlers are optimized for I/O efficiency and robustly handle file-system constraints.

| Method | Description | Input | Output | Status |
| :--- | :--- | :--- | :--- | :--- |
| `read_csv` | Reads a CSV file into a DataFrame. Supports delimiters (`sep`), header row selection (`header`), and column subsetting (`usecols`). | `None` | `DataFrame` | ✅ Available |
| `read_excel` | Reads an Excel file (`.xlsx`, `.xls`). Supports sheet selection (`sheet_name`) and cell ranges. | `None` | `DataFrame` | ✅ Available |
| `read_json` | Converts a JSON string or file to a DataFrame. Supports various orientations (`split`, `records`, `index`). | `None` | `DataFrame` | ✅ Available |
| `read_sql` | Executes a SQL query or reads a database table. Requires a SQLAlchemy connection string or object (`con`). | `None` | `DataFrame` | ✅ Available |
| `read_parquet` | Loads a Parquet object from the file path, highly efficient for columnar data. | `None` | `DataFrame` | ✅ Available |
| `to_csv` | Writes the DataFrame to a comma-separated values (csv) file. Options for index writing and separators. | `DataFrame` | `None` | ✅ Available |
| `to_excel` | Writes the DataFrame to an Excel sheet. | `DataFrame` | `None` | ✅ Available |
| `to_json` | Converts the DataFrame to a JSON string or file. | `DataFrame` | `None` | ✅ Available |
| `to_sql` | Writes records stored in the DataFrame to a SQL database. Supports `append`, `replace`, and `fail` modes (`if_exists`). | `DataFrame` | `None` | ✅ Available |
| `read_feather` | Reads a binary Feather file (fast IPC format). | `None` | `DataFrame` | 🚧 Planned |

### 3.2. DataQuality (Cleaning)
**Schema:** `dataProcessing/Schemas/DataQualitySchema.json`

**Purpose & Architecture:**
The **DataQuality** family focuses on the "Hygiene" and integrity of the dataset. Its primary mandate is to detect and rectify anomalies before meaningful analysis or modeling begins. This includes strategies for handling missing data (imputation vs. deletion), enforcing rigorous type constraints (schema validation), and eliminating redundancy (deduplication). In the ETL context, this corresponds to the "Clean" phase. Operations in this family are designed to be resilient and restorative, ensuring that downstream components receive high-fidelity data. They typically preserve the schema (except when dropping columns) and are essential for production-grade pipelines.

| Method | Description | Input | Output | Status |
| :--- | :--- | :--- | :--- | :--- |
| `dropna` | Removes rows or columns containing missing values (NaN). Use `subset` to check specific columns and `thresh` for density. | `DataFrame` | `DataFrame` | ✅ Available |
| `fillna` | Fills missing values with a specified `value` (scalar/dict) or uses a method like `ffill`/`bfill`. | `DataFrame` | `DataFrame` | ✅ Available |
| `drop_duplicates` | Removes duplicate rows. Use `subset` to consider specific columns for uniqueness and `keep` to determine which to retain. | `DataFrame` | `DataFrame` | ✅ Available |
| `replace` | Replaces values dynamically. Accepts scalars, lists, or dictionaries (`to_replace` -> `value`). Supports regex. | `DataFrame` | `DataFrame` | ✅ Available |
| `astype` | Casts a pandas object to a specified `dtype` (e.g., `int32`, `float`, `category`). | `DataFrame` | `DataFrame` | ✅ Available |
| `interpolate` | Interpolates missing values using various methods (`linear`, `time`, `index`). Useful for time-series. | `DataFrame` | `DataFrame` | ✅ Available |

### 3.3. DataTransform (Transformation)
**Schema:** `dataProcessing/Schemas/DataTransformSchema.json`

**Purpose & Architecture:**
The **DataTransform** family represents the core "T" (Transform) in ETL, dealing with the modification of data *values* and *features*. Unlike DataQuality, which fixes errors, DataTransform is about creating new value: deriving new columns, normalizing numerical ranges, mapping categorical values, and applying complex business logic. This family handles element-wise operations, mathematical computations, string manipulation, and feature engineering. It allows for the injection of domain-specific rules into the pipeline, transforming raw inputs into analytical features ready for modeling, reporting, or visualization.

| Method | Description | Input | Output | Status |
| :--- | :--- | :--- | :--- | :--- |
| `apply` | Applies a function along an axis of the DataFrame. Use for complex row-wise (`axis=1`) or column-wise logic. | `DataFrame` | `DataFrame` | ✅ Available |
| `rename` | Alters axes labels (index or columns). Pass a dict to `columns` or `index` (e.g., `{'old_name': 'new_name'}`). | `DataFrame` | `DataFrame` | ✅ Available |
| `assign` | Assigns new columns to a DataFrame. Useful for deriving new features from existing ones in a method chain. | `DataFrame` | `DataFrame` | ✅ Available |
| `clip` | Trims values at input threshold(s). Replaces values outside the boundary with boundary values. | `DataFrame` | `DataFrame` | ✅ Available |
| `to_datetime` | Converts an argument to datetime. Useful for parsing string dates. | `DataFrame` | `DataFrame` | ✅ Available |
| `cut` | Bins values into discrete intervals. Use for converting continuous variables into categorical bins. | `DataFrame` | `DataFrame` | ✅ Available |
| `qcut` | Quantile-based discretization. Discretize variable into equal-sized buckets based on rank or sample quantiles. | `DataFrame` | `DataFrame` | ✅ Available |
| `round` | Round a DataFrame to a variable number of decimal places. | `DataFrame` | `DataFrame` | 🚧 Planned |
| `eval` | Evaluate a string describing operations on DataFrame columns. High performance for large data. | `DataFrame` | `DataFrame` | 🚧 Planned |

### 3.4. DataAccess (Selection/Filtering)
**Schema:** `dataProcessing/Schemas/DataAccessSchema.json`

**Purpose & Architecture:**
The **DataAccess** family provides the mechanisms for slicing, dicing, and filtering the dataset. It answers the fundamental question: "Which subset of data are we interested in?" This family includes powerful querying capabilities, index-based selection, and conditional filtering. Architecturally, these operations are often placed early in the pipeline to "Push Down Predicates"—reducing the working set of data as soon as possible. This improves performance and reduces memory footprint by discarding unnecessary rows or columns before expensive transformations occur. It supports both label-based (`loc`) and position-based (`iloc`) access patterns, closely mimicking SQL `SELECT` and `WHERE` clauses.

| Method | Description | Input | Output | Status |
| :--- | :--- | :--- | :--- | :--- |
| `query` | Queries the columns of a DataFrame with a boolean expression string (e.g. "A > B"). | `DataFrame` | `DataFrame` | ✅ Available |
| `filter` | Subsets the dataframe rows or columns according to the specified index labels or column names. | `DataFrame` | `DataFrame` | ✅ Available |
| `head` | Returns the first `n` rows. Useful for previewing data. | `DataFrame` | `DataFrame` | ✅ Available |
| `tail` | Returns the last `n` rows. | `DataFrame` | `DataFrame` | ✅ Available |
| `loc` | Accesses a group of rows and columns by label(s) or a boolean array. | `DataFrame` | `DataFrame/Series` | ✅ Available |
| `iloc` | Purely integer-location based indexing for selection by position. | `DataFrame` | `DataFrame/Series` | ✅ Available |
| `select_dtypes` | Returns a subset of the DataFrame's columns based on the column dtypes (e.g., `include=['number']`). | `DataFrame` | `DataFrame` | ✅ Available |
| `isin` | Whether elements in DataFrame are contained in `values`. | `DataFrame` | `DataFrame` | 🚧 Planned |
| `between` | Return boolean Series equivalent to left <= series <= right. | `DataFrame` | `DataFrame` | 🚧 Planned |

### 3.5. DataAggregate (Aggregation)
**Schema:** `dataProcessing/Schemas/DataAggregateSchema.json`

**Purpose & Architecture:**
The **DataAggregate** family is responsible for summarization and reduction. It transforms granular, transaction-level data into higher-level insights by grouping records and computing statistics (sums, averages, counts). This family handles the "Split-Apply-Combine" strategy central to modern data analysis. Beyond simple group-based aggregation, it also manages temporal aggregations like rolling windows, expanding horizons, and exponentially weighted windows, which are critical for time-series analysis. Use this family when you need to change the granularity of your data from individual rows to summary reports or trend lines.

| Method | Description | Input | Output | Status |
| :--- | :--- | :--- | :--- | :--- |
| `groupby` | Groups DataFrame using a mapper or by a series of columns. Precursor to aggregation. | `DataFrame` | `GroupBy` | ✅ Available |
| `agg` | Aggregates using one or more operations over the specified axis. | `DataFrame/GroupBy` | `DataFrame` | ✅ Available |
| `rolling` | Provides rolling window calculations (e.g., moving average). Requires `window` size. | `DataFrame` | `Rolling` | ✅ Available |
| `corr` | Computes pairwise correlation of columns, excluding NA/null values. | `DataFrame` | `DataFrame` | ✅ Available |
| `expanding` | Provides expanding transformations. | `DataFrame` | `Expanding` | 🚧 Planned |

### 3.6. DataReshape (Structuring)
**Schema:** `dataProcessing/Schemas/DataReshapeSchema.json`

**Purpose & Architecture:**
The **DataReshape** family manipulates the *structure* and *topology* of the DataFrame, rather than just its values. It handles the reorientation of axes (pivoting, melting), the combination of multiple datasets (merging, joining), and the sorting of records. This family is crucial when the physical layout of the data needs to change to suit a specific analysis algorithm or visualization tool (e.g., converting "wide" data to "long" format for plotting). It deals with fundamental changes to the index and column hierarchy, often altering the dimensionality of the table.

| Method | Description | Input | Output | Status |
| :--- | :--- | :--- | :--- | :--- |
| `sort_values` | Sorts by the values along either axis. Requires `by` (column name). | `DataFrame` | `DataFrame` | ✅ Available |
| `pivot_table` | Creates a spreadsheet-style pivot table as a DataFrame. | `DataFrame` | `DataFrame` | ✅ Available |
| `melt` | Unpivots a DataFrame from wide to long format, optionally leaving identifier variables set. | `DataFrame` | `DataFrame` | ✅ Available |
| `merge` | Merges DataFrame or named Series objects with a database-style join. **Requires** `right_df` in execution context. | `DataFrame` (+ `right_df`) | `DataFrame` | ✅ Available |
| `concat` | Concatenates pandas objects along a particular axis. | `List[DataFrame]` | `DataFrame` | 🚧 Planned |
| `stack` | Stacks the prescribed level(s) from columns to index. | `DataFrame` | `DataFrame` | 🚧 Planned |
| `unstack` | Unstacks (pivots) a level of the (multi)index to the columns. | `DataFrame` | `DataFrame` | 🚧 Planned |

---
**End of Registry**
