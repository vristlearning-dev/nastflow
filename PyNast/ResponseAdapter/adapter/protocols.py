from __future__ import annotations

from typing import Protocol, TypeVar, TYPE_CHECKING
from PyNast.ResponseAdapter.builders import ISectionBuilder

if TYPE_CHECKING:
    from .interfaces import IAdapterInput

# This is the generic type variable that will be used by
# both the factory interface and the DisplaySectionAssembler.
SectionBuilder = TypeVar('SectionBuilder', bound=ISectionBuilder, covariant=True)


class ISectionBuilderFactory(Protocol[SectionBuilder]):
    """
    An abstract interface for a factory that creates ISectionBuilder instances.

    This interface is generic, allowing consumers to depend on a factory
    that produces a specific *type* of builder (SectionBuilder), adhering to
    the Dependency Inversion Principle.
    """

    def create(self, adapter_input: IAdapterInput) -> SectionBuilder:
        """
        Creates a new, lightweight SectionBuilder instance for a single
        request, injecting the required context.
        """
        ...