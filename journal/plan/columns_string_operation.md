Nice — I’ll treat `ColumnStringHandler` as a new **OperationFamily** for pipeline steps that perform vectorized string work on column(s). Below I did (1) targeted web research summary of the relevant pandas string APIs and column-renaming practices, (2) a concrete list of string-oriented operations your `ColumnStringHandler` family should support (with parameters + behavior), (3) suggested validation / parameter schema guidance for each operation, (4) example PipelineStep payloads you can register/use in your `TransformationRegistry`, and (5) implementation / safety notes (NA handling, performance, regex flags). I cite the authoritative pandas docs and practical guides I used so you can follow up. 

# Key references I used

* pandas `Series.str` reference (vectorized string accessor and full method list). ([Pandas][1])
* Pandas user guide — "Working with text data" (shows typical workflows and NA behavior). ([Pandas][2])
* `Series.str.contains` docs (regex / case / na handling). ([Pandas][3])
* `Series.str.extract` docs (capture groups → DataFrame columns). ([Pandas][4])
* `DataFrame.rename` docs (recommended API for renaming columns). ([Pandas][5])

---

# Summary of important pandas facts (short)

1. Use the `.str` accessor to get vectorized string operations on a Series/Index; these methods are fast and NA-safe in most cases. ([Pandas][1])
2. Most `.str` methods accept regex flags/parameters (e.g. `contains`, `extract`, `replace`, `split`) and return Series (or DataFrame for `extract` with `expand=True`). NA values are preserved by default unless the method offers `na=` param. ([Pandas][3])
3. For renaming column labels, prefer `DataFrame.rename(columns=...)` (supports mapping functions or dict). Use `.str` on `df.columns` (an Index) to vectorize label transformations: `df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')`. ([Pandas][5])

---

# Suggested `ColumnStringHandler` OperationFamily — operations & semantics

Below are recommended **operation names** (method keys you can register in your TransformationRegistry) with expected `parameters` and behavior. These align with pandas `.str` methods and typical column-name manipulations.

> Implementation note: keep `operation_family: "ColumnStringHandler"` and `method` one of the names below. Use `on_column` for DataFrame column(s) to operate on (single string or list).

---

## 1. `normalize_column_names`

* **Purpose**: canonicalize column labels (strip, lower, replace spaces/punctuation).
* **Parameters**:

  * `actions`: list ordered of `["strip", "lower", "upper", {"replace": {"pat":" ", "repl":"_"}} , {"regex_replace": {"pat":"[^0-9a-z_]", "repl":""}}]` — or allow a compact flags object.
  * `inplace`: bool (default True)
* **Input/Output**: operates on `df.columns` (Index); returns DataFrame (modified or new).
* **Notes**: implement by applying sequence to `df.columns.str.*` and `df.rename(columns=...)`. Use `regex_replace` for pattern removal.

**Example usage**:

```json
{
  "operation_family":"ColumnStringHandler",
  "method":"normalize_column_names",
  "parameters": {
    "actions": ["strip", "lower", {"regex_replace":{"pat":"\\s+","repl":"_"}}, {"regex_replace":{"pat":"[^0-9a-z_]", "repl":""}}],
    "inplace": true
  }
}
```

---

## 2. `column_case` (lower/upper/title/capitalize)

* **Parameters**: `case`: one of `["lower","upper","title","capitalize","swapcase"]`, `on_column` (or applies to all columns if `on_column` omitted), `inplace`.
* **Behavior**: for data in columns (Series), applies `df[col].str.lower()` etc. If target is `df.columns`, use `df.columns = df.columns.str.lower()`.

---

## 3. `strip` / `lstrip` / `rstrip`

* **Parameters**: `chars` (optional), `on_column` (string/list or `"columns"` to mean operate on labels), `inplace`.
* **Behavior**: vectorized `.str.strip(chars)` on Series or `df.columns.str.strip()` for label trimming.

---

## 4. `replace` (string replace, regex enabled)

* **Parameters**: `pat` (str), `repl` (str), `regex` (bool, default True), `flags` (int), `on_column`, `inplace`.
* **Behavior**: use `Series.str.replace(pat, repl, regex=regex, flags=flags)`; for labels use `df.columns = df.columns.str.replace(...)`.
* **Caveat**: if `regex=True`, ensure `pat` is valid regex; consider escaping user strings when regex not intended.

---

## 5. `contains_filter`

* **Purpose**: filter rows where a column contains pattern.
* **Parameters**: `pat`, `case` (bool default True), `regex` (bool default True), `na` (bool or fill), `on_column`.
* **Output**: boolean mask or filtered DataFrame (configurable).
* **Docs**: `Series.str.contains(pat, case=..., na=..., regex=...)`. ([Pandas][3])

---

## 6. `startswith` / `endswith`

* **Parameters**: `pat`, `case`, `na`, `on_column`.
* **Output**: boolean Series or filtered DataFrame.

---

## 7. `split_to_columns`

* **Purpose**: split a string column into multiple columns.
* **Parameters**: `pat` or `sep`, `n` (max splits), `expand` (True default), `new_columns` (optional list of names), `on_column`.
* **Output**: DataFrame with new columns (or nested Series if `expand=False`).
* **Implementation**: `df[ new_columns ] = df[col].str.split(pat, n=n, expand=True)`.

---

## 8. `extract_regex`

* **Purpose**: extract capture groups into columns.
* **Parameters**: `pat` (regex with groups), `flags` (int), `expand` (True), `new_columns` (optional).
* **Output**: DataFrame of extracted groups (per `Series.str.extract`). ([Pandas][4])
* **Example**: extract `r'(?P<area>\\d{3})-(?P<number>\\d{7})'` into `area`, `number`.

---

## 9. `pad_zfill` / `pad` (zfill, rjust, ljust)

* **Parameters**: `width` (int), `side` (`left`/`right`/`both`), `fillchar`, `on_column`.
* **Use-case**: standardize numeric identifier strings (phone, codes).

---

## 10. `validate_length` / `isnumeric` / `isalnum` / `isalpha`

* **Purpose**: validation checks on column strings.
* **Parameters**: `min_len`, `max_len`, `predicate` (e.g., `isnumeric`, `isalnum`), `na_policy` (`fail`/`ignore`/`treat_as_false`).
* **Output**: boolean mask or raise validation error (configurable).

---

## 11. `remove_punctuation` / `normalize_whitespace`

* **Parameters**: `punctuation_chars` (or built-in default), `collapse_spaces` (bool).
* **Implementation**: `df[col].str.replace(r'[^\w\s]','', regex=True)` then `str.replace(r'\s+',' ', regex=True)`.

---

## 12. `join_columns` (concat multiple columns into one string column)

* **Parameters**: `on_columns` (list), `sep` (string), `new_column`.
* **Implementation**: `df[new] = df[on_columns].astype(str).agg(sep.join, axis=1)` or `df[on_columns].fillna('').apply(lambda r: sep.join(r), axis=1)` but prefer vectorized `agg`.

---

# Recommended parameter-validation schema (pseudocode)

Use similar validation patterns as your existing Step classes (see BaseStep/Steps.py). Example Pydantic-style specification for ColumnStringHandler steps:

```python
operation_family: Literal["ColumnStringHandler"] = "ColumnStringHandler"
method: Literal[
  "normalize_column_names","column_case","strip","replace","contains_filter",
  "split_to_columns","extract_regex","pad_zfill","validate_length","remove_punctuation","join_columns"
]
on_column: Optional[Union[str, List[str]]] = None  # required for column data ops
parameters: Dict[str, Any]  # validated per-method
```

For each `method`, create method-specific parameter validators (check types, required keys, acceptable values). Mirror how DataAccessStep/DataTransformStep implement method-specific validation in your codebase. (See DataAccessStep/DataTransformStep patterns in the project for examples.) 

---

# Example PipelineStep payloads (concrete)

1. Normalize labels:

```json
{
  "operation_family":"ColumnStringHandler",
  "method":"normalize_column_names",
  "parameters":{
    "actions":["strip","lower", {"regex_replace":{"pat":"\\s+","repl":"_"}}, {"regex_replace":{"pat":"[^0-9a-z_]","repl":""}} ],
    "inplace": true
  }
}
```

2. Extract area-code and number from `phone` column:

```json
{
  "operation_family":"ColumnStringHandler",
  "method":"extract_regex",
  "on_column":"phone",
  "parameters":{
    "pat":"(?P<area>\\d{3})[- ]?(?P<number>\\d{7})",
    "expand": true,
    "new_columns":["area","number"]
  }
}
```

3. Filter rows where `name` contains 'smith' (case-insensitive):

```json
{
  "operation_family":"ColumnStringHandler",
  "method":"contains_filter",
  "on_column":"name",
  "parameters":{
    "pat":"smith",
    "case": false,
    "regex": false,
    "na": false,
    "output":"filter"   // optional flag: "mask" or "filter"
  }
}
```

---

# Implementation notes & gotchas

1. **NA behavior**: Pandas `.str` methods typically preserve NA. Some methods accept `na=` (e.g., `contains`) to control returned boolean for NA. Always allow an `na` parameter in your step schema so callers can choose how to treat missing values. ([Pandas][2])

2. **Performance**: `.str` methods are vectorized and much faster than `apply` with Python functions. Avoid `df.apply(lambda x: ...)` for string transforms unless absolutely necessary. Use `.str` and `Series.astype(str)` when needed.

3. **Regex vs literal**: Provide an explicit `regex` boolean. If your users sometimes pass patterns that are not regex, ensure you escape patterns or set `regex=False`. `str.replace` changed behavior between pandas versions; always be explicit about `regex=`. ([Pandas][1])

4. **Column label transforms vs column data transforms**: Distinguish `on_column="__labels__"` or a special knob to act on `df.columns` vs operating on data in a Series. For label transforms use `df.columns = df.columns.str...` and then `df.rename(...)` when mapping needed. ([Pandas][5])

5. **Return semantics**: steps can either (a) modify DataFrame in-place and return it, (b) return new DataFrame, or (c) return masks / intermediate Series. Make `output_mode` explicit (`"inplace"`, `"new_df"`, `"mask"`, `"extracted_columns"`).

6. **Security**: If you support `eval`/`lambda` strings for dynamic functions (you have this in pipeline code), document heavy warnings and avoid `eval` on untrusted payloads.

---

# How to register with your existing Registry pattern

* Add `ColumnStringHandler` as a new `operation_family` in your `Steps.py`/Pydantic schema (like `DataTransformStep` etc.). Provide literal `method` choices and method-specific parameter validators. See your `Steps.py` approach for other families. 
* Provide a `ColumnStringHandlerStep` concrete class (subclass of `BaseDataOperationStep`) implementing `_validate_config` and `_apply_operation` analogous to DataAccessStep/DataTransformStep patterns (reuse same exception handling style). For `extract_regex` return a DataFrame of extracted columns or assign into original DF depending on `parameters.new_columns`.
* Register transformation factories in your TransformationRegistry using the `RegistryManagerF` design (FactoryEntry) so the Implementation can be lazy-built when requested. Your `BaseRegistryManager` and `RegistryManagerF` utilities make this straightforward. 

---

# Minimal example implementation sketch (pseudo/Python)

```python
class ColumnStringHandlerStep(BaseDataOperationStep):
    operation_family = "ColumnStringHandler"
    valid_methods = ["normalize_column_names","extract_regex","contains_filter", ...]
    def _validate_config(self, config):
        super()._validate_config(config)
        if config["operation_family"] != "ColumnStringHandler":
            raise ValueError(...)
        if config["method"] not in self.valid_methods:
            raise ValueError(...)
        # method-specific checks...
    def _apply_operation(self, df):
        method = self.method
        p = self.parameters.copy()
        if method == "normalize_column_names":
            cols = df.columns
            s = cols.str
            for act in p["actions"]:
                if act == "strip": cols = cols.str.strip()
                elif act == "lower": cols = cols.str.lower()
                elif isinstance(act, dict) and "regex_replace" in act:
                    cols = cols.str.replace(act["regex_replace"]["pat"],
                                            act["regex_replace"]["repl"],
                                            regex=True)
            df.columns = cols
            return df
        if method == "extract_regex":
            # use df[p['on_column']].str.extract(...)
            ...
```

(This follows the structure of DataAccessStep/DataTransformStep in your codebase). 

---

# Test cases to add to unit tests

* Normalizing labels with spaces, punctuation → expected `_` replacement and only `[a-z0-9_]` characters.
* `extract_regex` with named groups returns DataFrame with named columns.
* `contains_filter` with `regex=False` treats pattern literally.
* Behavior when `on_column` is missing or column not found → raises KeyError consistent with your other steps.
* NA behavior: rows with `NaN` in column with `contains_filter(..., na=False)` produce False.

---

If you want, I can now:

* produce the **full Pydantic schema** additions for `Steps.py` (exact code ready to drop into your repo), and
* write the **ColumnStringHandlerStep** concrete class implementation (patterned exactly like your other step modules, including method-by-method validators and `_apply_operation`), and
* create **unit tests** (pytest) with the sample payloads above.

Tell me which of those you want first and I’ll produce the code and tests inline. (No browsing required for that next step.)

[1]: https://pandas.pydata.org/docs/reference/api/pandas.Series.str.html?utm_source=chatgpt.com "pandas.Series.str — pandas 2.3.3 documentation"
[2]: https://pandas.pydata.org/docs/user_guide/text.html?utm_source=chatgpt.com "Working with text data — pandas 2.3.3 documentation"
[3]: https://pandas.pydata.org/docs/reference/api/pandas.Series.str.contains.html?utm_source=chatgpt.com "pandas.Series.str.contains — pandas 2.3.3 documentation"
[4]: https://pandas.pydata.org/docs/reference/api/pandas.Series.str.extract.html?utm_source=chatgpt.com "pandas.Series.str.extract — pandas 2.3.3 documentation"
[5]: https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.rename.html?utm_source=chatgpt.com "pandas.DataFrame.rename — pandas 2.3.3 documentation"


---
Perfect. Below are **clean, runnable Python code snippets for EACH `ColumnStringHandler` case**, written in a **pipeline-executor friendly style** (pure, vectorized, no side effects unless explicit).

Assumptions used in all snippets:

```python
import pandas as pd
import re
```

---

## 1️⃣ `normalize_column_names`

```python
def normalize_column_names(df: pd.DataFrame, actions: list[str | dict]) -> pd.DataFrame:
    cols = df.columns

    for act in actions:
        if act == "strip":
            cols = cols.str.strip()
        elif act == "lower":
            cols = cols.str.lower()
        elif act == "upper":
            cols = cols.str.upper()
        elif isinstance(act, dict) and "regex_replace" in act:
            cfg = act["regex_replace"]
            cols = cols.str.replace(cfg["pat"], cfg["repl"], regex=True)
        else:
            raise ValueError(f"Unknown action: {act}")

    df = df.copy()
    df.columns = cols
    return df
```

---

## 2️⃣ `column_case`

```python
def column_case(df: pd.DataFrame, column: str, case: str) -> pd.DataFrame:
    fn = {
        "lower": "lower",
        "upper": "upper",
        "title": "title",
        "capitalize": "capitalize",
        "swapcase": "swapcase",
    }.get(case)

    if not fn:
        raise ValueError("Invalid case option")

    df = df.copy()
    df[column] = getattr(df[column].str, fn)()
    return df
```

---

## 3️⃣ `strip / lstrip / rstrip`

```python
def strip_column(df: pd.DataFrame, column: str, mode="strip", chars=None) -> pd.DataFrame:
    fn = {
        "strip": "strip",
        "lstrip": "lstrip",
        "rstrip": "rstrip",
    }[mode]

    df = df.copy()
    df[column] = getattr(df[column].str, fn)(chars)
    return df
```

---

## 4️⃣ `replace` (regex or literal)

```python
def replace_string(
    df: pd.DataFrame,
    column: str,
    pat: str,
    repl: str,
    regex: bool = True,
    flags: int = 0,
) -> pd.DataFrame:
    df = df.copy()
    df[column] = df[column].str.replace(
        pat, repl, regex=regex, flags=flags
    )
    return df
```

---

## 5️⃣ `contains_filter`

```python
def contains_filter(
    df: pd.DataFrame,
    column: str,
    pat: str,
    *,
    case=True,
    regex=True,
    na=False,
    output="filter",
):
    mask = df[column].str.contains(
        pat, case=case, regex=regex, na=na
    )
    return mask if output == "mask" else df[mask]
```

---

## 6️⃣ `startswith / endswith`

```python
def prefix_suffix_filter(
    df: pd.DataFrame,
    column: str,
    pat: str,
    mode="startswith",
    na=False,
):
    fn = {
        "startswith": df[column].str.startswith,
        "endswith": df[column].str.endswith,
    }[mode]

    return fn(pat, na=na)
```

---

## 7️⃣ `split_to_columns`

```python
def split_to_columns(
    df: pd.DataFrame,
    column: str,
    sep=None,
    pat=None,
    n=-1,
    new_columns=None,
):
    df = df.copy()
    result = df[column].str.split(sep=sep or pat, n=n, expand=True)

    if new_columns:
        result.columns = new_columns

    df[result.columns] = result
    return df
```

---

## 8️⃣ `extract_regex`

```python
def extract_regex(
    df: pd.DataFrame,
    column: str,
    pat: str,
    flags=0,
    new_columns=None,
):
    extracted = df[column].str.extract(pat, flags=flags)

    if new_columns:
        extracted.columns = new_columns

    df = df.copy()
    for col in extracted.columns:
        df[col] = extracted[col]

    return df
```

---

## 9️⃣ `pad_zfill / pad`

```python
def pad_string(
    df: pd.DataFrame,
    column: str,
    width: int,
    side="left",
    fillchar="0",
):
    df = df.copy()

    if side == "left":
        df[column] = df[column].str.pad(width, side="left", fillchar=fillchar)
    elif side == "right":
        df[column] = df[column].str.pad(width, side="right", fillchar=fillchar)
    elif side == "both":
        df[column] = df[column].str.pad(width, side="both", fillchar=fillchar)
    else:
        raise ValueError("Invalid side")

    return df
```

---

## 🔟 `validate_length / isnumeric / isalpha / isalnum`

```python
def validate_string(
    df: pd.DataFrame,
    column: str,
    predicate="isnumeric",
    min_len=None,
    max_len=None,
    na_policy="treat_as_false",
):
    s = df[column]

    pred_map = {
        "isnumeric": s.str.isnumeric(),
        "isalpha": s.str.isalpha(),
        "isalnum": s.str.isalnum(),
    }

    mask = pred_map[predicate]

    if min_len is not None:
        mask &= s.str.len() >= min_len
    if max_len is not None:
        mask &= s.str.len() <= max_len

    if na_policy == "fail" and mask.isna().any():
        raise ValueError("NA values found during validation")

    return mask.fillna(False)
```

---

## 1️⃣1️⃣ `remove_punctuation / normalize_whitespace`

```python
def clean_text(
    df: pd.DataFrame,
    column: str,
    *,
    remove_punct=True,
    normalize_space=True,
):
    df = df.copy()
    s = df[column]

    if remove_punct:
        s = s.str.replace(r"[^\w\s]", "", regex=True)

    if normalize_space:
        s = s.str.replace(r"\s+", " ", regex=True).str.strip()

    df[column] = s
    return df
```

---

## 1️⃣2️⃣ `join_columns`

```python
def join_columns(
    df: pd.DataFrame,
    columns: list[str],
    new_column: str,
    sep=" ",
):
    df = df.copy()
    df[new_column] = (
        df[columns]
        .astype(str)
        .fillna("")
        .agg(sep.join, axis=1)
    )
    return df
```

---

## ✅ Architectural Fit (Important)

All snippets are:

* ✔ **Vectorized**
* ✔ **Pure / stateless**
* ✔ **Executor-safe**
* ✔ **TransformationRegistry compatible**
* ✔ **Easy to wrap inside `apply()` handlers**

These can now be:

* Wrapped as **method handlers** inside `ColumnStringHandlerRegistry`
* Auto-resolved via your **TransformationSpec → Registry → Executor** pipeline
* Covered with **simple pytest table-driven tests**

---

### Next logical steps

If you want, I can:

1. **Wrap all of these into a single `ColumnStringHandlerRegistry` class**
2. **Generate `TransformationSpec` auto-derivation for this family**
3. **Write pytest tests for each operation**
4. **Show how Executor invokes these with Artifact lineage**

Just say the word.

----
Perfect — let’s **freeze the surface area first** 👍
Below is a **clean, exhaustive, discussion-ready list of handler methods** for the `ColumnStringHandler` **OperationFamily**, grouped logically so we can review, merge, drop, or optimize **one by one**.

I’m intentionally listing **method names only + intent**, no code yet, so we focus on **API correctness, minimalism, and executor fit**.

---

# 📦 `ColumnStringHandler` — Handler Method Index (V1)

---

## 🧱 A. Column **Label (Schema) Operations**

*(Operate on `df.columns` / Index, not row data)*

> These are **schema-level** transformations.

1. **`normalize_column_names`**

   * Canonicalize labels (strip, case, regex replace, whitespace)
   * 🔑 Primary schema normalization entrypoint

2. **`column_labels_case`**

   * Change case of column labels (`lower`, `upper`, `title`, …)

3. **`strip_column_labels`**

   * Strip whitespace / chars from column labels

4. **`replace_in_column_labels`**

   * Regex or literal replace on labels

5. **`validate_column_labels`**

   * Validate label format (length, allowed charset, uniqueness)

👉 *Discussion focus later*:
Should these be **separate methods** or **folded into `normalize_column_names` only**?

---

## 🧱 B. Column **Data – In-Place String Transforms**

*(Operate on values inside one or more columns)*

> These **mutate string content**, not structure.

6. **`column_case`**

   * Lower / upper / title / capitalize / swapcase

7. **`strip`**

   * Strip whitespace or chars

8. **`replace`**

   * Regex / literal string replacement

9. **`remove_punctuation`**

   * Remove punctuation characters

10. **`normalize_whitespace`**

* Collapse multiple spaces, trim ends

11. **`pad`**

* Left / right / both padding

12. **`zfill`**

* Zero-fill numeric identifiers

👉 *Likely optimization*:
`remove_punctuation + normalize_whitespace` → single `clean_text`?

---

## 🔍 C. Boolean / Predicate Operations

*(Return mask or filtered DataFrame)*

> These are **non-mutating**, decision-oriented steps.

13. **`contains_filter`**

* Regex or literal contains check

14. **`startswith`**

* Prefix check

15. **`endswith`**

* Suffix check

16. **`string_predicate`**

* `isnumeric`, `isalpha`, `isalnum`, etc.

17. **`validate_length`**

* Min / max length validation

👉 *Important design question*:
Do these:

* return **mask**
* or **filtered DF**
* or **raise on failure**
  (should be explicit via `output_mode`)

---

## 🧩 D. Structural Column-Creating Operations

*(Change DataFrame shape)*

> These **add columns**.

18. **`split_to_columns`**

* Split a string column into multiple columns

19. **`extract_regex`**

* Extract regex capture groups into columns

20. **`join_columns`**

* Concatenate multiple columns into one

👉 *Executor note*:
These create **new Artifacts** conceptually (schema change).

---

## 🧪 E. Validation-Only Operations

*(Do not modify data)*

21. **`validate_string_format`**

* Combined checks: predicate + length + regex

22. **`assert_no_null_strings`**

* Fail if NA present in string columns

👉 *Design question*:
Should validation live here or in a **separate Validation family** later?

---

## 🧭 F. Utility / Meta Operations (Optional / Advanced)

> Optional but useful for pipelines.

23. **`cast_to_string`**

* Force column(s) to string dtype

24. **`fillna_string`**

* Fill NA with constant string

25. **`copy_column`**

* Duplicate column before transformation

---

# 🔢 Count Summary

| Category            | Count          |
| ------------------- | -------------- |
| Column label ops    | 5              |
| In-place transforms | 7              |
| Predicate / filter  | 5              |
| Structural ops      | 3              |
| Validation          | 2              |
| Utility             | 3              |
| **Total**           | **25 methods** |

This is a **reasonable upper bound**.
We will almost certainly **collapse this to ~12–15** after optimization.

---

# 🎯 Proposed Discussion Order (Recommended)

To stay disciplined and architectural:

1️⃣ **Column label operations** (schema purity)
2️⃣ **Structural ops** (split / extract / join)
3️⃣ **Predicate semantics** (mask vs filter vs fail)
4️⃣ **Text cleaning transforms** (merge aggressively)
5️⃣ **Validation boundary** (stay or split family)

---

### Your move

Pick **one method name** (e.g. `normalize_column_names`, `contains_filter`, `extract_regex`) and say:

> “Let’s optimize **X**”

We’ll deep-dive it:

* Final signature
* Keep / drop / merge decision
* Executor behavior
* TransformationSpec mapping
* Error semantics

Discussion mode ON 🔍


---
# ColumnNameStringRegistry

## Intent

`ColumnNameStringRegistry` is a **schema-level transformation registry** whose sole responsibility is to apply **vectorized string operations to DataFrame column names**.

It deliberately **does not operate on column values**, rows, or cell-level data. Its scope is strictly limited to the DataFrame **header (`df.columns`)**, which in pandas is represented by a `pd.Index`.

This registry acts as a **dynamic adapter** over pandas `Index.str` APIs, exposing a controlled, executor-safe interface for header normalization and hygiene within the pipeline engine.

---

## Motivation

In data pipelines, column-name inconsistencies are one of the most common and expensive sources of downstream failure:

* Mixed casing (`UserName` vs `username`)
* Whitespace and punctuation (`Total Cost ($)`)
* Invalid characters for downstream systems
* Unstable schemas across ingestion sources

Traditional designs attempt to solve this by creating **many small, hard-coded handlers** such as:

* `lowercase_columns`
* `replace_spaces_in_columns`
* `strip_column_names`

This approach leads to:

* Registry explosion
* Redundant code
* Tight coupling to pandas internals

`ColumnNameStringRegistry` solves this by introducing **one generic, dynamic mechanism** that can apply **any safe `Index.str` operation** at runtime, without pre-registering individual methods.

---

## Our Goal

The goals of this registry are intentionally narrow and architectural:

1. **Target only DataFrame headers** (`df.columns`)
2. **Use pandas vectorized operations** (`Index.str.*`) exclusively
3. **Avoid schema and registry explosion**
4. **Remain executor-friendly** (pure, deterministic, stateless)
5. **Integrate cleanly with TransformationSpec and TransformationRegistry**
6. **Allow future pandas string methods without code changes**

This registry is a **foundation primitive**, not a macro layer.

---

## Design Principles

### 1. Schema-Level Only

* No access to row data
* No column value mutation
* No filtering or masking

### 2. Dynamic Resolution

* Operations are resolved dynamically via `getattr(Index.str, op)`
* No static per-method registration

### 3. Safety via Allowlist

* Only explicitly allowed string operations can be executed
* Dangerous or structural operations are excluded

### 4. Deterministic Output

* Every operation must return an Index-like object
* Output length must match input column count

---

## Allowed Operations (V1)

The registry enforces a strict allowlist of safe, deterministic `Index.str` methods:

* `lower`
* `upper`
* `title`
* `capitalize`
* `swapcase`
* `strip`
* `lstrip`
* `rstrip`
* `replace`
* `slice`
* `pad`
* `zfill`

Operations that return non-Index results (e.g. `split`, `extract`, `cat`) are intentionally excluded.

---

## Core API

```python
class ColumnNameStringRegistry:
    def apply(
        self,
        df: pd.DataFrame,
        *,
        op: str,
        kwargs: dict | None = None,
    ) -> pd.DataFrame:
        """
        Apply a vectorized Index.str operation to DataFrame column names.
        """
```

This single method is the **only public API** of the registry.

---

## Execution Flow

1. Receive a `pd.DataFrame`
2. Retrieve `df.columns` dynamically
3. Access `Index.str`
4. Resolve the requested operation (`op`) dynamically
5. Execute the operation with provided keyword arguments
6. Validate output type and length
7. Assign the transformed Index back to `df.columns`
8. Return a new DataFrame

---

## Implementation

```python
from typing import Dict, Any
import pandas as pd


class ColumnNameStringRegistry:
    """
    Dynamic registry for applying vectorized pandas Index.str operations
    on DataFrame column names (schema-level only).
    """

    ALLOWED_OPS: set[str] = {
        "lower",
        "upper",
        "title",
        "capitalize",
        "swapcase",
        "strip",
        "lstrip",
        "rstrip",
        "replace",
        "slice",
        "pad",
        "zfill",
    }

    def apply(
        self,
        df: pd.DataFrame,
        *,
        op: str,
        kwargs: Dict[str, Any] | None = None,
    ) -> pd.DataFrame:
        if not isinstance(df, pd.DataFrame):
            raise TypeError("df must be a pandas DataFrame")

        if op not in self.ALLOWED_OPS:
            raise ValueError(f"Operation '{op}' is not allowed for column names")

        kwargs = kwargs or {}
        index = df.columns

        if not hasattr(index, "str"):
            raise TypeError("DataFrame columns do not support string operations")

        accessor = index.str

        if not hasattr(accessor, op):
            raise AttributeError(f"Index.str has no operation '{op}'")

        try:
            result = getattr(accessor, op)(**kwargs)
        except Exception as exc:
            raise RuntimeError(
                f"Failed to apply Index.str.{op} with kwargs={kwargs}"
            ) from exc

        if not isinstance(result, (pd.Index, pd.Series)):
            raise TypeError(
                f"Index.str.{op} returned unsupported type: {type(result)}"
            )

        if len(result) != len(index):
            raise ValueError("Result length mismatch after column operation")

        new_df = df.copy()
        new_df.columns = pd.Index(result)
        return new_df
```

---

## Usage Examples

### Example 1: Normalize column casing

```python
registry = ColumnNameStringRegistry()

df = registry.apply(df, op="lower")
```

### Example 2: Replace whitespace with underscores

```python
df = registry.apply(
    df,
    op="replace",
    kwargs={"pat": r"\\s+", "repl": "_", "regex": True},
)
```

### Example 3: Multi-step normalization (pipeline-style)

```python
df = registry.apply(df, op="strip")
df = registry.apply(df, op="lower")
df = registry.apply(
    df,
    op="replace",
    kwargs={"pat": r"[^0-9a-z_]", "repl": "", "regex": True},
)
```

---

## Architectural Fit

* **PipelineStep**: calls this registry via a single `str_op` method
* **TransformationSpec**: derived dynamically from `op`
* **Executor**: remains dumb and sequential
* **Registry**: minimal, dynamic, future-proof

---

## Non-Goals (Explicit)

* No column value transformations
* No row-level filtering
* No validation semantics
* No macro logic (handled at higher layers)

---

## Summary

`ColumnNameStringRegistry` is a **low-level, high-leverage primitive** that enables powerful, safe, and extensible column-name normalization without bloating the pipeline architecture.

It embodies the design philosophy of:

> *One generic capability, many behaviors expressed as data.*
