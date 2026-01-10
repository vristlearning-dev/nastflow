"""
PyNast.ResponseAdapter.builders
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

This package provides the builders and factories for constructing
all parts of the response, from individual display sections to the
final response envelopes.

It exposes a single, clean public API.

Public API:
    - ISectionBuilder: The core interface for any section builder.
    - SectionBuilder: The primary V3 implementation for building sections.
    - SectionBuilderFactory: Creates instances of the SectionBuilder.
    - InternalResponseFactory, ClientResponseFactory: Create response envelopes.
    - ResponsePipeline: The high-level orchestrator for the entire response build.
"""

from typing import TYPE_CHECKING, Any
import importlib

__all__ = [
    "ISectionBuilder",
    "SectionBuilder",
    "SectionBuilderFactory",
    "InternalResponseFactory",
    "ClientResponseFactory",
    "ResponsePipeline",
]

_lazy_imports = {
    "ISectionBuilder": ".section_builders.base_builder",
    "SectionBuilder": ".section_builders.section_builder",
    "SectionBuilderFactory": ".factories.section_builder_factory",
    "InternalResponseFactory": ".factories.envelope_factory",
    "ClientResponseFactory": ".factories.envelope_factory",
    "ResponsePipeline": ".response_orchestration.response_builder",
}

if TYPE_CHECKING:
    # Imports for static type checkers only
    from .section_builders.base_builder import ISectionBuilder  # noqa: F401
    from .section_builders.section_builder import SectionBuilder  # noqa: F401
    from .factories.section_builder_factory import SectionBuilderFactory  # noqa: F401
    from .factories.envelope_factory import InternalResponseFactory, ClientResponseFactory  # noqa: F401
    from .response_orchestration.response_builder import ResponsePipeline  # noqa: F401

def __getattr__(name: str) -> Any:
    if name in _lazy_imports:
        module = importlib.import_module(_lazy_imports[name], __package__)
        value = getattr(module, name)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

def __dir__() -> list:
    return sorted(list(globals().keys()) + list(_lazy_imports.keys()))
