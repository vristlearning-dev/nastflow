# Pipeline Schema vs Codebase Analysis Report

**Date:** 10 January 2026
**Objective:** Audit the synchronization between the Design-Time Schemas (`dataProcessing/Schemas/`) and the Runtime Registries (`PyNast/NastFlow/operations/`).

---

## 1. Family: DataIO

**Schema Source:** `dataProcessing/Schemas/DataIOSchema.json`
**Code Source:** `PyNast/NastFlow/operations/io.py`

### Method Alignment

| Method | Defined in Schema | Implemented in Registry | Status |
| :--- | :---: | :---: | :--- |
| `read_csv` | ✅ | ✅ | **Synced** |
| `to_csv` | ✅ | ✅ | **Synced** |
| `read_excel` | ✅ | ✅ | **Synced** |
| `to_excel` | ✅ | ✅ | **Synced** |
| `read_json` | ✅ | ✅ | **Synced** |
| `to_json` | ✅ | ✅ | **Synced** |
| `read_sql` | ✅ | ✅ | **Synced** |
| `to_sql` | ✅ | ✅ | **Synced** |
| `read_parquet` | ✅ | ✅ | **Synced** |
| `to_parquet` | ✅ | ✅ | **Synced** |
| `read_pickle` | ✅ | ✅ | **Synced** |
| `to_pickle` | ✅ | ✅ | **Synced** |
| `read_feather` | ✅ | ❌ | **Missing in Code** |
| `to_feather` | ✅ | ❌ | **Missing in Code** |

### Parameter Validation
*   **Schema:** Provides detailed parameter definitions (e.g., `sep`, `header`, `usecols` for `read_csv`).
*   **Code:** Uses `**params` kwargs passing directly to pandas functions.
*   **Risk:** Low. The code accepts whatever the user provides. The schema correctly restricts valid inputs.

### Action Items
1.  **Implement Feather Support:** Add `handle_read_feather` and `handle_to_feather` to `io.py` to match schema capabilities.

## 2. Family: DataTransform

**Schema Source:** `dataProcessing/Schemas/DataTransformSchema.json`
**Code Source:** `PyNast/NastFlow/operations/transform.py`

### Method Alignment

| Method | Defined in Schema | Implemented in Registry | Status |
| :--- | :---: | :---: | :--- |
| `fillna` | ✅ | ✅ | **Synced** |
| `dropna` | ✅ | ✅ | **Synced** |
| `replace` | ✅ | ✅ | **Synced** |
| `astype` | ✅ | ✅ | **Synced** |
| `apply` | ✅ | ✅ | **Synced** |
| `rename` | ✅ | ✅ | **Synced** |
| `drop_duplicates` | ✅ | ✅ | **Synced** |
| `assign` | ✅ | ✅ | **Synced** |
| `clip` | ✅ | ✅ | **Synced** |
| `to_datetime` | ✅ | ✅ | **Synced** |
| `cut` | ✅ | ✅ | **Synced** |
| `qcut` | ✅ | ✅ | **Synced** |
| `round` | ✅ | ❌ | **GAP** |
| `eval` | ✅ | ❌ | **GAP** |
| `transform` | ✅ | ❌ | **GAP** |
| `pipe` | ✅ | ❌ | **GAP** |
| `bfill` | ✅ | ❌ | **GAP** |
| `ffill` | ✅ | ❌ | **GAP** |
| `interpolate` | ✅ | ❌ | **GAP** |
| `applymap` | ✅ | ❌ | **GAP** |
| `tz_localize` | ✅ | ❌ | **GAP** |
| `tz_convert` | ✅ | ❌ | **GAP** |
| Math Ops (`add`, `sub`...) | ✅ | ❌ | **GAP** |

### Analysis
The `DataTransform` family shows significant divergence. The Schema definitions are much richer than the current Python implementation. The Schema supports time-series (`resample`, `tz_*`), advanced aggregation, and math operations that are absent in the `transform.py` handler.

### Action Items
1.  **Prioritize Implementation:**
    *   **High Priority:** `round`, `bfill`, `ffill` (Common cleaning tasks).
    *   **Medium Priority:** `interpolate`, `transform`, `eval`.
    *   **Low Priority:** `pipe`, `applymap` (Advanced/Legacy).
2.  **Update Registry:** Implement the missing handler functions in `transform.py` to support the full schema capability.

## 3. Family: DataAccess

**Schema Source:** `dataProcessing/Schemas/DataAccessSchema.json`
**Code Source:** `PyNast/NastFlow/operations/access.py`

### Method Alignment

| Method | Defined in Schema | Implemented in Registry | Status |
| :--- | :---: | :---: | :--- |
| `query` | ✅ | ✅ | **Synced** |
| `filter` | ✅ | ✅ | **Synced** |
| `head` | ✅ | ✅ | **Synced** |
| `tail` | ✅ | ✅ | **Synced** |
| `sample` | ✅ | ✅ | **Synced** |
| `drop` | ✅ | ✅ | **Synced** |
| `loc` | ✅ | ✅ | **Synced** |
| `iloc` | ✅ | ✅ | **Synced** |
| `select_dtypes` | ✅ | ✅ | **Synced** |
| `isin` | ✅ | ❌ | **GAP** |
| `between` | ✅ | ❌ | **GAP** |
| `mask` | ✅ | ❌ | **GAP** |
| `where` | ✅ | ❌ | **GAP** |
| `take` | ✅ | ❌ | **GAP** |

### Analysis
Basic filtering methods are present, but element-wise selection methods (`isin`, `between`) and conditional masking (`mask`, `where`) are missing from the registry.

### Action Items
1.  **Implement Selection Methods:** Add `isin`, `between` handlers.

## 4. Family: DataAggregate

**Schema Source:** `dataProcessing/Schemas/DataAggregateSchema.json`
**Code Source:** `PyNast/NastFlow/operations/aggregate.py`

### Method Alignment

| Method | Defined in Schema | Implemented in Registry | Status |
| :--- | :---: | :---: | :--- |
| `groupby` | ✅ | ✅ | **Synced** |
| `agg`/`aggregate` | ✅ | ✅ | **Synced** |
| `rolling` | ✅ | ✅ | **Synced** |
| `corr` | ✅ | ✅ | **Synced** |
| `expanding` | ✅ | ❌ | **GAP** |
| `ewm` | ✅ | ❌ | **GAP** |
| `cov` | ✅ | ❌ | **GAP** |
| `skew` | ✅ | ❌ | **GAP** |
| `kurtosis` | ✅ | ❌ | **GAP** |

### Analysis
Core aggregations exist, but statistical functions (`cov`, `skew`) and advanced window functions (`ewm`, `expanding`) are missing.

## 5. Family: DataQuality

**Schema Source:** `dataProcessing/Schemas/DataQualitySchema.json`
**Code Source:** `PyNast/NastFlow/operations/quality.py`

### Method Alignment
**Status:** ✅ **PERFECT SYNC**
All methods defined in the schema (`dropna`, `fillna`, `drop_duplicates`, `replace`, `astype`, `interpolate`) are implemented in the registry.

## 6. Family: DataReshape

**Schema Source:** `dataProcessing/Schemas/DataReshapeSchema.json`
**Code Source:** `PyNast/NastFlow/operations/reshape.py`

### Method Alignment

| Method | Defined in Schema | Implemented in Registry | Status |
| :--- | :---: | :---: | :--- |
| `sort_values` | ✅ | ✅ | **Synced** |
| `pivot_table` | ✅ | ✅ | **Synced** |
| `melt` | ✅ | ✅ | **Synced** |
| `merge` | ✅ | ✅ | **Synced** |
| `sort_index` | ✅ | ❌ | **GAP** |
| `rank` | ✅ | ❌ | **GAP** |
| `pivot` | ✅ | ❌ | **GAP** |
| `stack` | ✅ | ❌ | **GAP** |
| `unstack` | ✅ | ❌ | **GAP** |
| `join` | ✅ | ❌ | **GAP** |
| `concat` | ✅ | ❌ | **GAP** |
| `append` | ✅ | ❌ | **GAP** |

### Analysis
Significant gaps in structural operations. Basic sorting and melting exist, but hierarchical index manipulation (`stack`/`unstack`) and concatenation are missing.

**Critical Issue:** The `merge` operation expects a second DataFrame input. The schema defines this as a `right` parameter (string ID), but the code `handle_merge` expects `kwargs['right_df']`. The **Engine Executor** must bridge this gap by resolving the `right` ID from the ArtifactStore and injecting it into `kwargs`.

### Action Items
1.  **Implement Stack/Unstack:** Essential for reshaping.
2.  **Fix Merge Protocol:** Ensure Engine handles multi-input resolution correctly for `merge` and `concat`.