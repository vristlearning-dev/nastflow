from typing import Any, Optional, Callable, Iterable, List, Generic, TypeVar, cast
from typing import Annotated

from pydantic import Field, BeforeValidator, AfterValidator, TypeAdapter, ValidationError

# The base type being validated (e.g., str, int, Literal[...])
T = TypeVar("T")


class ValidatedField(Generic[T]):
    """
    A lightweight, reusable utility for validating a single value using Pydantic's
    `Annotated` + `TypeAdapter` machinery. Designed for ad-hoc, fail-fast validation
    without creating full models.

    Features / improvements over the original:
    - Properly includes `Field(...)` constraints in the Annotated metadata.
    - Validates that all provided validators are callables early, with clear errors.
    - Accepts additional metadata (extra validators / wrappers) as an iterable.
    - Uses a `cast(Any, Annotated[...])` construction which is compatible with
      both runtime and static type checkers (mypy) when needed.
    - Provides adapter caching with an explicit `reset_adapter()` method.
    - Small convenience helpers: `is_valid()` and a readable `__repr__`.

    Example
    -------
    >>> status = ValidatedField(str, field_constraints=Field(min_length=3))
    >>> status.validate("ok")
    Traceback (most recent call last):
      ...  # raises ValidationError because min_length=3
    >>> status.validate("good")  # returns 'good'
    'good'
    """

    def __init__(
        self,
        base_type: Any,
        field_constraints: Optional[Any] = None,  # typically a pydantic Field(...)
        before_validators: Optional[Iterable[Callable[[Any], Any]]] = None,
        after_validators: Optional[Iterable[Callable[[Any], Any]]] = None,
        extra_metadata: Optional[Iterable[Any]] = None,
        *,
        reuse_adapter: bool = True,
    ) -> None:
        self.base_type = base_type
        self.field_constraints = field_constraints
        self.before_validators: List[Callable[[Any], Any]] = (
            list(before_validators) if before_validators is not None else []
        )
        self.after_validators: List[Callable[[Any], Any]] = (
            list(after_validators) if after_validators is not None else []
        )
        self.extra_metadata: List[Any] = list(extra_metadata) if extra_metadata is not None else []

        # Basic runtime validation of inputs to fail fast and give helpful errors.
        for fn in (*self.before_validators, *self.after_validators):
            if not callable(fn):
                raise TypeError(f"validator items must be callable, got {type(fn)!r}: {fn!r}")

        # Build metadata for Annotated[...] in the recommended order:
        # 1) Field constraints
        # 2) Before validators (pre-processing)
        # 3) After validators (post-checks)
        # 4) Any extra metadata the user supplied (PlainValidator, WrapValidator, etc.)
        metadata: List[Any] = []
        if self.field_constraints is not None:
            metadata.append(self.field_constraints)
        metadata.extend(BeforeValidator(fn) for fn in self.before_validators)
        metadata.extend(AfterValidator(fn) for fn in self.after_validators)
        metadata.extend(self.extra_metadata)

        # Construct the Annotated type. Use `cast(Any, Annotated[...])` which is
        # both runtime-correct and quiets older/strict static analyzers if necessary.
        self.annotated_type = cast(Any, Annotated[self.base_type, *metadata])

        # Adapter caching control
        self._reuse_adapter = bool(reuse_adapter)
        self._adapter: Optional[TypeAdapter] = None

    @property
    def adapter(self) -> TypeAdapter[T]:
        """Lazily create and cache the TypeAdapter for reuse.

        If `reuse_adapter` was set to False at construction, this will recreate the
        adapter on each access (rarely useful). Use `reset_adapter()` to explicitly
        drop the cached adapter if you mutate the annotated type after construction.
        """
        if self._adapter is None:
            self._adapter = TypeAdapter(self.annotated_type)
        return self._adapter

    def reset_adapter(self) -> None:
        """Clear the cached TypeAdapter so it will be rebuilt on next access."""
        self._adapter = None

    def validate(self, value: Any) -> T:
        """Validate and coerce a single value.

        Returns the validated/coerced value on success. On failure the underlying
        pydantic `ValidationError` (or the exception raised by the adapter) will
        propagate to the caller so they can inspect detailed error information.
        """
        # Let the underlying TypeAdapter raise its native exceptions so callers
        # receive full pydantic diagnostics. We don't swallow or re-wrap here to
        # avoid masking useful context.
        return self.adapter.validate_python(value)

    def is_valid(self, value: Any) -> bool:
        """Quick boolean check whether `value` validates. Does not raise."""
        try:
            self.validate(value)
            return True
        except Exception:
            return False

    def __repr__(self) -> str:
        return (
            f"ValidatedField(base_type={self.base_type!r}, "
            f"field_constraints={self.field_constraints!r}, "
            f"before_validators={self.before_validators!r}, "
            f"after_validators={self.after_validators!r}, "
            f"extra_metadata={self.extra_metadata!r})"
        )

    @classmethod
    def from_field(
        cls,
        base_type: Any,
        field: Any,
        *,
        before_validators: Optional[Iterable[Callable[[Any], Any]]] = None,
        after_validators: Optional[Iterable[Callable[[Any], Any]]] = None,
        extra_metadata: Optional[Iterable[Any]] = None,
    ) -> "ValidatedField":
        """Convenience constructor when you already have a pydantic Field(...) object."""
        return cls(
            base_type,
            field_constraints=field,
            before_validators=before_validators,
            after_validators=after_validators,
            extra_metadata=extra_metadata,
        )
