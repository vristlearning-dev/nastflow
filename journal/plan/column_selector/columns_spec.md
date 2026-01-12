Good — now we’ll **lock the design** in a way that fits *exactly* with our existing registry + pipeline architecture.
I’ll keep this **focused, architectural, and implementation-oriented**.

---

# 1️⃣ SelectorSpec (Pydantic) — WHAT it is and WHY

### Role of `SelectorSpec`

`SelectorSpec` is the **validated, declarative contract** for column selection.

It answers only this question:

> “Is this selector description *structurally valid*?”

It does **NOT**:

* touch pandas
* know about `Index`
* execute anything

This mirrors our **PipelineStep / TransformSpec** philosophy perfectly.

---

## 1.1 Core principles (important)

* One **base spec**
* Multiple **concrete specs**
* Discriminated by `type`
* Recursive (for AND / OR / NOT)
* Immutable & serializable

---

## 1.2 BaseSelectorSpec

```python
from pydantic import BaseModel, Field
from typing import Literal, Optional

class BaseSelectorSpec(BaseModel):
    type: str = Field(..., description="Selector type identifier")
    negate: Optional[bool] = Field(
        default=False,
        description="Invert the selector result"
    )

    class Config:
        extra = "forbid"
```

Why this matters:

* `extra="forbid"` prevents silent schema drift
* `negate` gives cheap NOT without wrapping

---

## 1.3 Atomic Selector Specs

### Name selector

```python
class NameSelectorSpec(BaseSelectorSpec):
    type: Literal["name"]
    value: str
```

### Names list

```python
class NamesSelectorSpec(BaseSelectorSpec):
    type: Literal["names"]
    values: list[str]
```

### Position selector

```python
class PositionSelectorSpec(BaseSelectorSpec):
    type: Literal["position"]
    value: Optional[int] = None
    start: Optional[int] = None
    stop: Optional[int] = None
    step: Optional[int] = None
```

Rule enforced later:

* either `value`
* or slice fields

---

### Regex selectors (kept explicit)

```python
class RegexContainsSelectorSpec(BaseSelectorSpec):
    type: Literal["regex_contains"]
    pattern: str
    case_sensitive: bool = True
```

```python
class RegexMatchSelectorSpec(BaseSelectorSpec):
    type: Literal["regex_match"]
    pattern: str
    case_sensitive: bool = True
```

```python
class RegexFullMatchSelectorSpec(BaseSelectorSpec):
    type: Literal["regex_fullmatch"]
    pattern: str
    case_sensitive: bool = True
```

Explicit > clever.
This avoids ambiguity and UX confusion.

---

### Starts / Ends / Equals

```python
class StartsWithSelectorSpec(BaseSelectorSpec):
    type: Literal["starts_with"]
    value: str
    case_sensitive: bool = True
```

```python
class EndsWithSelectorSpec(BaseSelectorSpec):
    type: Literal["ends_with"]
    value: str
    case_sensitive: bool = True
```

```python
class EqualsSelectorSpec(BaseSelectorSpec):
    type: Literal["equals"]
    value: str
    case_sensitive: bool = True
```

---

## 1.4 Combinator Specs (Recursive)

```python
from typing import List, Union

SelectorSpec = Union[
    NameSelectorSpec,
    NamesSelectorSpec,
    PositionSelectorSpec,
    RegexContainsSelectorSpec,
    RegexMatchSelectorSpec,
    RegexFullMatchSelectorSpec,
    StartsWithSelectorSpec,
    EndsWithSelectorSpec,
    EqualsSelectorSpec,
    "AndSelectorSpec",
    "OrSelectorSpec",
    "NotSelectorSpec",
]
```

```python
class AndSelectorSpec(BaseSelectorSpec):
    type: Literal["and"]
    selectors: List[SelectorSpec]
```

```python
class OrSelectorSpec(BaseSelectorSpec):
    type: Literal["or"]
    selectors: List[SelectorSpec]
```

```python
class NotSelectorSpec(BaseSelectorSpec):
    type: Literal["not"]
    selector: SelectorSpec
```

This is **structural recursion**, same as our pipeline graph model.

---

# 2️⃣ DSL → SelectorFactory Registry — HOW execution is deferred

Now the **important separation**:

| Layer           | Responsibility            |
| --------------- | ------------------------- |
| DSL / JSON      | Describe intent           |
| SelectorSpec    | Validate intent           |
| SelectorFactory | Build executable selector |
| Selector        | Execute on `Index`        |

---

## 2.1 Selector (runtime object)

```python
class ColumnSelector:
    def select(self, columns):
        raise NotImplementedError
```

Pure runtime logic, no validation.

---

## 2.2 Factory Signature (CRITICAL)

```python
def factory(spec: BaseSelectorSpec) -> ColumnSelector
```

Factories:

* accept **validated spec**
* return **runtime selector**
* must be pure

---

## 2.3 SelectorFactoryRegistry (matches our registry pattern)

You already have this pattern in:

* `ResponseProfileRegistryManager`
* `PydanticRegistryManager`

So we reuse it.

```python
class SelectorFactoryRegistry(RegistryManagerF[str, ColumnSelector]):
    pass
```

### Registry key = `spec.type`

Example registration:

```python
registry.register(
    "name",
    lambda spec: NameSelector(spec.value)
)
```

```python
registry.register(
    "regex_contains",
    lambda spec: RegexSelector(
        pattern=spec.pattern,
        case=spec.case_sensitive
    )
)
```

---

## 2.4 Recursive Factory Resolution (IMPORTANT)

```python
def build_selector(spec: BaseSelectorSpec) -> ColumnSelector:
    selector = registry.get(spec.type)(spec)

    if spec.negate:
        return NotSelector(selector)

    return selector
```

For combinators:

```python
def and_factory(spec: AndSelectorSpec):
    return AndSelector(
        *[build_selector(s) for s in spec.selectors]
    )
```

This is **identical in spirit** to:

* PipelineStep → StepNode
* TransformSpec → Executor binding

---

# 3️⃣ End-to-End Flow (Lock this mental model)

```
JSON DSL
   ↓
SelectorSpec (Pydantic validation)
   ↓
SelectorFactoryRegistry
   ↓
ColumnSelector objects
   ↓
Index.str / Index ops
   ↓
Selected columns
```

No shortcuts.
No pandas leakage.

---

# 4️⃣ Why this fits our architecture PERFECTLY

| our System      | Selector System         |
| ---------------- | ----------------------- |
| PipelineStep     | SelectorSpec            |
| RegistryManagerF | SelectorFactoryRegistry |
| TransformSpec    | SelectorSpec            |
| Executor         | ColumnSelector          |
| Lazy resolution  | Lazy selector building  |
| Declarative      | Declarative             |

This is not accidental — it’s the **same pattern**, reused correctly.

