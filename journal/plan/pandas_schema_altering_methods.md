# Pandas Methods that Alter DataFrame Schema

This document lists common pandas methods that can alter a DataFrame's schema (i.e., its column names, count, types, or row count), grouped by the type of operation.

### Column & Index Manipulation
*   `[x]` `.rename()`: Alters the labels of columns or the index.
*   `[x]` `.set_index()`: Promotes one or more columns to become the DataFrame's index.
*   `[x]` `.reset_index()`: Converts the current index into a column, reverting to a default integer index.
*   `[x]` `.add_prefix()` / `.add_suffix()`: Adds a string prefix or suffix to all column names.
*   `[x]` `.transpose()` or `.T`: Swaps the rows and columns, completely reshaping the DataFrame.

### Adding or Removing Columns
*   `[x]` `.drop()`: Removes specified columns (or rows) from the DataFrame.
*   `[x]` `.assign()`: Creates one or more new columns.
*   `[ ]` `df['new_col'] = ...`: Adds a new column via direct assignment.
*   `[ ]` `.pop()`: Removes a single column and returns it as a Series.
*   `[ ]` `.get_dummies()`: Converts a categorical column into multiple new dummy/indicator columns.
*   `[ ]` `.str.split(expand=True)`: Splits a string column into two or more new columns.
*   `[ ]` `.str.extract(expand=True)`: Extracts regex capture groups from a string column into new columns.

### Reshaping, Merging & Joining
*   `[x]` `.melt()`: Transforms a DataFrame from a wide format to a long format, reducing columns and increasing rows.
*   `[x]` `.pivot()`: Transforms a DataFrame from a long format to a wide format, creating new columns from row values.
*   `[x]` `.pivot_table()`: Creates a spreadsheet-style pivot table, creating new columns and an aggregated index.
*   `[ ]` `.merge()`: Joins two DataFrames together based on common columns, potentially changing row and column count.
*   `[ ]` `.join()`: Joins two DataFrames based on their indices.
*   `[ ]` `.concat()`: Appends one or more DataFrames together, increasing row count (or column count if `axis=1`).
*   `[ ]` `.stack()` / `.unstack()`: Pivots levels of a MultiIndex from columns to rows or vice-versa.
*   `[ ]` `.explode()`: Transforms list-like entries in a column into separate rows.

### Aggregation & Grouping
*   `[x]` `.groupby().agg()`: Groups data and applies aggregation functions, resulting in one row per group.
*   `[ ]` `.groupby().size()` / `.count()`: Reduces grouped data to a Series of counts, changing the structure.
*   `[ ]` `.resample()`: Resamples time-series data (e.g., daily to monthly), changing the number of rows.
*   `[ ]` `.crosstab()`: Computes a frequency table of factors, creating a completely new DataFrame structure.

### Filtering & Data Type Conversion
*   `[x]` `.dropna()`: Removes rows that contain missing values (NaN).
*   `[x]` `.drop_duplicates()`: Removes duplicate rows, changing the row count.
*   `[x]` `.astype()`: Casts one or more columns to a new data type (dtype).
*   `[ ]` `.to_numeric()` / `.to_datetime()`: Converts column dtypes to numeric or datetime formats.

---
## Column-Centric & Value-Based Methods

This list focuses on methods that are applied based on columns, or are directly related to managing or manipulating column values.

### Column Selection & Access
*   `[ ]` `df['col']`: Selects a single column, returning a Series.
*   `[ ]` `df[['col1', 'col2']]`: Selects multiple columns, returning a DataFrame.
*   `[ ]` `df.loc[:, 'col_name']`: Column selection by label using `.loc`.
*   `[ ]` `df.iloc[:, index]`: Column selection by integer position using `.iloc`.
*   `[ ]` `df.filter(items=['col1'], like='substring')`: Selects columns by label, substring, or regex.
*   `[x]` `df.columns.str.contains('pattern')`: Creates a boolean mask for column names using string methods.

### Column-wise Value Operations (Element-wise/Vectorized)
*   `[ ]` `df['col'] + other_col` or `df['col'] * scalar`: Vectorized arithmetic operations on column values.
*   `[ ]` `df['col'].apply(func)`: Applies a custom function element-wise along a column.
*   `[ ]` `df['col'].map(mapper)`: Maps values in a Series using a dict, Series, or function.
*   `[x]` `df['col'].fillna(value)`: Fills missing values within a column.
*   `[x]` `df['col'].replace(to_replace, value)`: Replaces specific values within a column.
*   `[ ]` `df['col'].clip(lower, upper)`: Trims values in a column to be within specified bounds.
*   `[ ]` `df.mask()` / `df.where()`: Conditionally replaces values in cells, often based on other columns.

### Column-wise Aggregations
*   `[x]` `df['col'].sum()`, `.mean()`, `.median()`, `.min()`, `.max()`, `.std()`: Calculates summary statistics for a column.
*   `[x]` `df['col'].value_counts()`: Counts unique values in a column.
*   `[x]` `df['col'].nunique()`: Returns the number of unique values in a column.
*   `[x]` `df['col'].describe()`: Generates descriptive statistics of a column.

### Column-wise Transformations
*   `[x]` `df['col'].astype(dtype)`: Converts the data type of a column.
*   `[ ]` `df['col'].rank()`: Assigns ranks to data within a column.
*   `[ ]` `df['col'].diff()`: Computes the difference between consecutive elements in a column.
*   `[ ]` `df['col'].shift()`: Shifts values in a column by a specified number of periods.
*   `[ ]` `df['col'].bfill()` / `df['col'].ffill()`: Backward/forward fills missing values within a column.
*   `[x]` `df.assign(new_col=...)`: Creates new columns based on operations involving existing columns.

### Column-wise String Operations (`.str` accessor)
*   `[x]` `df['col'].str.lower()`: Converts strings in a column to lowercase.
*   `[x]` `df['col'].str.upper()`: Converts strings in a column to uppercase.
*   `[x]` `df['col'].str.strip()`: Removes leading/trailing whitespace from strings in a column.
*   `[x]` `df['col'].str.contains('pattern')`: Checks if strings in a column contain a regex pattern.
*   `[x]` `df['col'].str.split(pat, expand=False/True)`: Splits strings in a column.
*   `[x]` `df['col'].str.replace('old', 'new')`: Replaces substrings in a column.
*   `[x]` `df['col'].str.startswith('prefix')`, `.str.endswith('suffix')`: Checks string prefixes/suffixes.
*   `[x]` `df['col'].str.removeprefix('prefix')`: Removes a prefix from strings in a column.
*   `[x]` `df['col'].str.removesuffix('suffix')`: Removes a suffix from strings in a column.

### Column-wise Datetime Operations (`.dt` accessor)
*   `[ ]` `df['col'].dt.year`, `.month`, `.day`, `.hour`, `.minute`, `.second`: Extracts components from datetime objects in a column.
*   `[ ]` `df['col'].dt.day_name()`: Extracts the day name from datetime objects.
*   `[ ]` `df['col'].dt.normalize()`: Normalizes dates, setting time components to midnight.

### Column-wise Categorical Operations (`.cat` accessor)
*   `[ ]` `df['col'].cat.categories`: Accesses the categories of a categorical column.
*   `[ ]` `df['col'].cat.add_categories()`, `.cat.remove_categories()`: Modifies the categories of a categorical column.

### Multi-column Dependent Operations
*   `[ ]` `df.corr()`: Computes pairwise correlation between columns.
*   `[ ]` `df.cov()`: Computes pairwise covariance between columns.
*   `[x]` `df.groupby(['col1', 'col2'])`: Groups the DataFrame by multiple columns.
*   `[x]` `df.pivot_table(index='idx_col', columns='col_for_new_cols', values='val_col')`: Uses multiple columns to reshape and aggregate data.
*   `[ ]` `df.merge(other_df, on='common_col')`: Joins DataFrames based on values in common columns.