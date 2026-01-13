# NastFlow Operation Registry Guide

*   **Status:** `DRAFT`
*   **Version:** `1.0`
*   **Purpose:** This document is the canonical reference for all available operations in the NastFlow engine. It provides a high-level overview of the pipeline structure and available operation families, acting as a bridge between user intent and the specific JSON schemas that define the technical details.

---

## 1. Top-Level Pipeline Structure

This section will explain the root structure of a NastFlow pipeline JSON file. It defines the main keys that encapsulate the entire process.

```json
{
  "pipeline_id": "unique_pipeline_identifier",
  "version": 1,
  "description": "A human-readable description of the pipeline's overall goal.",
  "steps": [
    // ... Array of PipelineStep objects ...
  ]
}
```

## 2. Pipeline Step Structure

This section will detail the anatomy of a single `PipelineStep` object. Each step represents one unit of work in the pipeline.

*   **`name`**: A human-readable, descriptive name for the step (e.g., "Load Source CSV").
*   **`operation_family`**: The high-level category of the operation. This guide lists all valid families.
*   **`method`**: The specific function to execute within the chosen family. The tables below list all valid methods for each family.
*   **`parameters`**: A JSON object containing the arguments for the chosen `method`. **Note:** This guide will *not* detail the parameters. For parameter information, you **must** refer to the specific schema file listed for each operation family.

```json
{
  "name": "Human-Readable Name for Step",
  "operation_family": "FamilyName",
  "method": "method_name",
  "parameters": {
    // ... see schema for details ...
  }
}
```

## 3. Special Helper Utilities

This section will describe powerful, expression-based methods that require special syntax within the `parameters` block.

### 3.1. Using Expression Strings with `eval`

*   **Family:** `DataTransform`
*   **Purpose:** To perform mathematical or boolean operations on columns using a concise string expression.
*   **Usage:** The `expr` parameter accepts a string that resembles a formula. To add a new column, use assignment syntax.
    *   **Example (New Column):** `"parameters": {"expr": "total_price = quantity * unit_price"}`
    *   **Example (Boolean Filter):** `"parameters": {"expr": "quantity > 5 and price < 100"}`

### 3.2. Using Lambda Functions with `assign`

*   **Family:** `DataTransform`
*   **Purpose:** To create new columns using row-wise logic via an anonymous `lambda` function.
*   **Usage:** The value in the `parameters` object must be a string starting with `lambda`. The `x` in the lambda represents a single row (a Series object).
    *   **Example:** `"parameters": {"full_name": "lambda x: x['first_name'] + ' ' + x['last_name']"}`

## 4. Operation Families

This is the central registry of all available operation families and their methods.

### 4.1. DataIO (Input/Output)

*   **Purpose & Architecture:** The DataIO family is the gateway for data ingress (reading) and egress (writing). It handles the connection to external data sources like files and databases. A `read_*` method is typically the first step in a pipeline, and a `to_*` method is the last.
*   **Table 1: DataIO Operations (Schema: `dataProcessing/Schemas/DataIOSchema.json`)**

| Method         | Description                                     | Common Use Case                                            | Input     | Output    |
| :------------- | :---------------------------------------------- | :--------------------------------------------------------- | :-------- | :-------- |
| `read_csv`     | Reads a comma-separated values (CSV) file.      | "Load the initial dataset from './data/source.csv'."       | `None`    | `DataFrame` |
| `to_csv`       | Writes the DataFrame to a CSV file.             | "Save the cleaned data to an output file."                 | `DataFrame` | `None`      |
| `read_excel`   | Reads a sheet from a Microsoft Excel file.      | "Import sales figures from 'Q1_Sales.xlsx'."               | `None`    | `DataFrame` |
| `to_excel`     | Writes the DataFrame to a Microsoft Excel file. | "Export the final report for business stakeholders."       | `DataFrame` | `None`      |
| `read_json`    | Reads data from a JSON file or string.          | "Load configuration data from a JSON file."                | `None`    | `DataFrame` |
| `to_json`      | Writes the DataFrame to a JSON file.            | "Output results to be consumed by a web application."      | `DataFrame` | `None`      |
| `read_sql`     | Reads data from a SQL table or query.           | "Pull customer data directly from the production DB."      | `None`    | `DataFrame` |
| `to_sql`       | Writes the DataFrame to a SQL table.            | "Archive the processed results into a database table."     | `DataFrame` | `None`      |
| `read_parquet` | Reads data from a Parquet file.                 | "Load a large dataset efficiently from a Parquet file."  | `None`    | `DataFrame` |
| `to_parquet`   | Writes the DataFrame to a Parquet file.         | "Save a large dataset in an efficient, columnar format." | `DataFrame` | `None`      |
| `read_pickle`  | Reads a pickled pandas object.                  | "Load a pre-processed DataFrame saved from a notebook."  | `None`    | `DataFrame` |
| `to_pickle`    | Writes a pandas object to a pickle file.        | "Save a complex DataFrame with its dtypes preserved."    | `DataFrame` | `None`      |
| `read_feather` | Reads data from a Feather file.                 | "Fast data loading for interoperability with R."         | `None`    | `DataFrame` |
| `to_feather`   | Writes the DataFrame to a Feather file.         | "Fast data saving for interoperability with R."          | `DataFrame` | `None`      |

### 4.2. DataQuality (Cleaning & Preparation)

*   **Purpose & Architecture:** This family focuses on data hygiene. Use these operations to handle missing values, correct data types, and remove duplicate entries. These are foundational steps for preparing a clean dataset for transformation or analysis.
*   **Table 2: DataQuality Operations (Schema: `dataProcessing/Schemas/DataQualitySchema.json`)**

| Method            | Description                               | Common Use Case                                          | Input     | Output    |
| :---------------- | :---------------------------------------- | :------------------------------------------------------- | :-------- | :-------- |
| `dropna`          | Removes rows or columns with missing values. | "Remove any rows that are missing an 'order_id'."        | `DataFrame` | `DataFrame` |
| `fillna`          | Fills missing (NaN) values.               | "Replace all missing 'age' values with the median age."  | `DataFrame` | `DataFrame` |
| `drop_duplicates` | Removes duplicate rows from the dataset.  | "Ensure each row represents a unique customer."          | `DataFrame` | `DataFrame` |
| `astype`          | Casts a column to a specified data type.  | "Convert the 'price' column from a string to a float."   | `DataFrame` | `DataFrame` |
| `replace`         | Replaces specified values with another value. | "Standardize country codes, e.g., 'US' -> 'USA'."      | `DataFrame` | `DataFrame` |
| `interpolate`     | Fills NaN values using an interpolation method. | "Estimate missing sensor readings based on their neighbors." | `DataFrame` | `DataFrame` |

### 4.3. DataTransform (Feature Creation & Modification)

*   **Purpose & Architecture:** This is the core transformation family, used for creating new columns, deriving new values, and applying business logic. Use this family for feature engineering and adding analytical value to your data.
*   **Table 3: DataTransform Operations (Schema: `dataProcessing/Schemas/DataTransformSchema.json`)**

| Method        | Description                                       | Common Use Case                                           | Input     | Output    |
| :------------ | :------------------------------------------------ | :-------------------------------------------------------- | :-------- | :-------- |
| `assign`      | Creates new columns from existing data.           | "Create 'full_name' from 'first_name' and 'last_name'."   | `DataFrame` | `DataFrame` |
| `eval`        | Evaluates a string expression to create columns.  | "Calculate 'total_cost = quantity * price'."            | `DataFrame` | `DataFrame` |
| `rename`      | Alters the labels of columns or the index.        | "Rename 'cust_id' column to 'customer_id'."               | `DataFrame` | `DataFrame` |
| `apply`       | Applies a function along an axis of the DataFrame. | "Apply a custom sentiment analysis function to 'review' text." | `DataFrame` | `DataFrame` |
| `to_datetime` | Converts a column to datetime objects.            | "Parse the 'order_date' string into a real date format."  | `DataFrame` | `DataFrame` |
| `cut`         | Bins continuous data into discrete intervals.     | "Group ages into bins like '0-18', '19-35', '36-50'."       | `DataFrame` | `DataFrame` |
| `qcut`        | Bins continuous data based on sample quantiles.   | "Group customers into quartiles based on their spending." | `DataFrame` | `DataFrame` |
| `clip`        | Trims values at specified input thresholds.       | "Cap all values in the 'score' column at a max of 100."   | `DataFrame` | `DataFrame` |
| `round`       | Rounds the values in a DataFrame to n decimal places. | "Round all prices to two decimal places."                 | `DataFrame` | `DataFrame` |
| `abs`         | Returns the absolute numeric value of each element. | "Get the absolute difference from a baseline value."      | `DataFrame` | `DataFrame` |
| `transform`   | Calls a function on self producing a DataFrame with the same axis shape. | "Standardize data within groups (e.g., z-score)."       | `DataFrame` | `DataFrame` |
| `bfill`       | Backward-fills NaN values.                        | "Fill missing stock prices with the next available price."  | `DataFrame` | `DataFrame` |
| `ffill`       | Forward-fills NaN values.                         | "Fill missing sensor data with the last known value."     | `DataFrame` | `DataFrame` |
| `applymap`    | Applies a function element-wise.                  | "Apply a custom formatting function to every cell."       | `DataFrame` | `DataFrame` |
| `pipe`        | Applies a function with the DataFrame as the first argument. | "Chain a custom function that takes a DataFrame as input."| `DataFrame` | `DataFrame` |
| `factorize`   | Encodes object values as an enumerated type.      | "Convert categorical 'city' names into integer codes."    | `DataFrame` | `DataFrame` |
| `resample`    | Resamples time-series data.                       | "Aggregate daily sales data into monthly totals."         | `DataFrame` | `Resampler` |
| `asfreq`      | Converts time-series to a specified frequency.    | "Ensure time-series has a value for every day."           | `DataFrame` | `DataFrame` |
| `tz_localize` | Localizes a time-zone-naive index to be time-zone-aware. | "Assign the 'UTC' timezone to a naive datetime index."  | `DataFrame` | `DataFrame` |
| `tz_convert`  | Converts a time-zone-aware index to a different time zone. | "Convert a 'UTC' timestamp to 'America/New_York'."   | `DataFrame` | `DataFrame` |

### 4.4. DataAccess (Selection & Filtering)

*   **Purpose & Architecture:** Use this family to select subsets of your data, either by filtering rows based on conditions or selecting specific columns. These operations are equivalent to `SELECT` and `WHERE` clauses in SQL.
*   **Table 4: DataAccess Operations (Schema: `dataProcessing/Schemas/DataAccessSchema.json`)**

| Method          | Description                                       | Common Use Case                                          | Input     | Output    |
| :-------------- | :------------------------------------------------ | :------------------------------------------------------- | :-------- | :-------- |
| `query`         | Filters rows using a boolean expression string.   | "Select all orders where `quantity > 10`."               | `DataFrame` | `DataFrame` |
| `filter`        | Subsets rows or columns based on index labels.    | "Keep only columns named 'product_id' and 'price'."      | `DataFrame` | `DataFrame` |
| `head`          | Returns the first `n` rows.                       | "Quickly inspect the first 5 rows of a dataset."         | `DataFrame` | `DataFrame` |
| `tail`          | Returns the last `n` rows.                        | "Check the most recent entries in a time-series dataset." | `DataFrame` | `DataFrame` |
| `sample`        | Returns a random sample of rows or columns.       | "Extract a random 10% of data for a quick analysis."     | `DataFrame` | `DataFrame` |
| `drop`          | Removes specified labels from rows or columns.    | "Remove the 'temporary_id' column."                     | `DataFrame` | `DataFrame` |
| `loc`           | Accesses rows/columns by label(s).                | "Retrieve data for customer 'CUST001' and 'CUST002'."    | `DataFrame` | `DataFrame` |
| `iloc`          | Accesses rows/columns by integer-location(s).     | "Get the first 10 rows and columns 3 to 5."             | `DataFrame` | `DataFrame` |
| `select_dtypes` | Returns a subset of columns based on their dtypes. | "Select all numeric columns for statistical analysis."    | `DataFrame` | `DataFrame` |
| `isin`          | Filters data based on whether values are in a given set. | "Select all rows where 'country' is 'USA' or 'Canada'." | `DataFrame` | `DataFrame` |
| `between`       | Filters data based on a numeric range.            | "Select all products with a price between $50 and $100."  | `DataFrame` | `DataFrame` |
| `mask`          | Filters data to where a condition is True.        | "Select all rows where a complex boolean condition is met." | `DataFrame` | `DataFrame` |
| `where`         | Replaces values where a condition is False.       | "Replace 'score' with 0 for all rows where 'is_valid' is False." | `DataFrame` | `DataFrame` |
| `take`          | Returns rows at specified positional indices.     | "Select rows at specific, non-contiguous integer locations." | `DataFrame` | `DataFrame` |

### 4.5. DataAggregate (Summarization)

*   **Purpose & Architecture:** This family is for performing "group by" style operations to summarize and aggregate data. Use it when you need to calculate statistics (e.g., sum, mean, count) for different groups within your dataset.
*   **Table 5: DataAggregate Operations (Schema: `dataProcessing/Schemas/DataAggregateSchema.json`)**

| Method      | Description                                     | Common Use Case                                            | Input                  | Output      |
| :---------- | :---------------------------------------------- | :--------------------------------------------------------- | :--------------------- | :---------- |
| `groupby`   | Groups DataFrame rows by one or more columns.   | "Calculate total sales per product category."              | `DataFrame`            | `GroupBy`   |
| `agg`       | Applies one or more aggregation functions.      | "Get the sum and mean of 'sales' for each group."          | `DataFrame` or `GroupBy` | `DataFrame` |
| `aggregate` | Alias for `agg`. Applies one or more aggregation functions. | "Alias for agg; get sum/mean of 'sales' for each group." | `DataFrame` or `GroupBy` | `DataFrame` |
| `rolling`   | Provides rolling window calculations.           | "Calculate a 7-day moving average of stock prices."        | `DataFrame`            | `Rolling`   |
| `expanding` | Provides expanding window calculations.         | "Calculate cumulative average customer spend."             | `DataFrame`            | `Expanding` |
| `ewm`       | Provides exponentially weighted window functions.| "Smooth time-series data with exponentially weighted averages." | `DataFrame`            | `EWM`       |
| `corr`      | Computes pairwise correlation of columns.       | "Find the correlation between 'sales' and 'advertising'." | `DataFrame`            | `DataFrame` |
| `cov`       | Computes pairwise covariance of columns.        | "Find the covariance between two numeric columns."         | `DataFrame`            | `DataFrame` |
| `skew`      | Computes the skewness of each numeric column.   | "Check for asymmetry in the data distribution."          | `DataFrame`            | `Series`    |
| `kurtosis`  | Computes the kurtosis of each numeric column.   | "Measure the 'tailedness' of the data distribution."     | `DataFrame`            | `Series`    |

### 4.6. DataReshape (Structuring)

*   **Purpose & Architecture:** Use this family to change the fundamental structure of your dataset. This includes pivoting data from a long to a wide format (or vice-versa), sorting, and joining different datasets together.
*   **Table 6: DataReshape Operations (Schema: `dataProcessing/Schemas/DataReshapeSchema.json`)**

| Method        | Description                                       | Common Use Case                                           | Input                     | Output    |
| :------------ | :------------------------------------------------ | :-------------------------------------------------------- | :------------------------ | :-------- |
| `sort_values` | Sorts DataFrame by the values of one or more columns. | "Order products by price from lowest to highest."         | `DataFrame`               | `DataFrame` |
| `sort_index`  | Sorts DataFrame by its index labels.              | "Order a time-series DataFrame chronologically."          | `DataFrame`               | `DataFrame` |
| `pivot_table` | Creates a spreadsheet-style pivot table.          | "Summarize sales data by region and product."             | `DataFrame`               | `DataFrame` |
| `melt`        | Unpivots DataFrame from wide to long format.      | "Transform sensor readings from wide columns into a single 'value' column." | `DataFrame`               | `DataFrame` |
| `merge`       | Merges DataFrames with a database-style join.     | "Combine customer demographics with their order history." | `DataFrame`, `DataFrame`  | `DataFrame` |
| `join`        | Joins columns of another DataFrame on index.      | "Add new columns from another table based on the index."  | `DataFrame`, `DataFrame`  | `DataFrame` |
| `concat`      | Concatenates pandas objects along an axis.        | "Append monthly sales reports into a single annual report." | `List[DataFrame]`         | `DataFrame` |
| `stack`       | Stacks the prescribed level(s) from columns to index. | "Convert a wide-format table into a multi-index Series." | `DataFrame`               | `DataFrame` or `Series` |
| `unstack`     | Unstacks the prescribed level from index to columns. | "Convert a multi-index Series back to a wide DataFrame." | `Series`                  | `DataFrame` |
| `append`      | Appends rows of other DataFrames to the end.      | "Quickly add new records from another file."              | `DataFrame`, `DataFrame`  | `DataFrame` |
| `rank`        | Computes numerical data ranks (1 through n).      | "Assign a sales rank to each employee."                   | `DataFrame`               | `DataFrame` |
| `pivot`       | Returns a reshaped DataFrame organized by given index / column values. | "Reshape data without aggregation."                      | `DataFrame`               | `DataFrame` |

### 4.7. ColumnString (Column Name Manipulation)

*   **Purpose & Architecture:** This specialized family is used exclusively for performing string operations on the column names (headers) of the DataFrame. It is essential for cleaning and standardizing column headers.
*   **Table 7: ColumnString Operations (Schema: `dataProcessing/Schemas/ColumnStringSchema.json`)**

| Method       | Description                                       | Common Use Case                                       | Input     | Output    |
| :----------- | :------------------------------------------------ | :---------------------------------------------------- | :-------- | :-------- |
| `lower`      | Converts all column names to lowercase.           | "Standardize all headers to be lowercase."            | `DataFrame` | `DataFrame` |
| `upper`      | Converts all column names to uppercase.           | "Make all headers uppercase for legacy systems."      | `DataFrame` | `DataFrame` |
| `strip`      | Removes leading/trailing whitespace from headers. | "Clean up messy headers like '  column_name  '."       | `DataFrame` | `DataFrame` |
| `lstrip`     | Removes leading whitespace from headers.          | "Clean up left-padded headers."                       | `DataFrame` | `DataFrame` |
| `rstrip`     | Removes trailing whitespace from headers.         | "Clean up right-padded headers."                      | `DataFrame` | `DataFrame` |
| `replace`    | Replaces a substring in column names.             | "Replace all spaces in headers with underscores."     | `DataFrame` | `DataFrame` |
| `capitalize` | Capitalizes the first letter of each header.      | "Ensure all headers start with a capital letter."     | `DataFrame` | `DataFrame` |
| `title`      | Title-cases each header.                          | "Convert 'user name' to 'User Name'."                 | `DataFrame` | `DataFrame` |
| `swapcase`   | Swaps the case of letters in each header.         | "Convert 'ColumnA' to 'cOLUMNa'."                     | `DataFrame` | `DataFrame` |
| `slice`      | Slices a substring from each header.              | "Get the first 3 characters of every column name."    | `DataFrame` | `DataFrame` |
| `pad`        | Pads headers with a specified character.          | "Pad all headers to a minimum length of 10."          | `DataFrame` | `DataFrame` |
| `zfill`      | Pads numeric headers with leading zeros.          | "Convert numeric header '1' to '001'."                | `DataFrame` | `DataFrame` |

---
**End of Registry**
