
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Type

# Import the V3 SectionConfig model required by the new interface
from PyNast.ResponseAdapter.profiles import SectionConfig

# Import the generic TypeVar from the strategy interface to ensure consistency
from PyNast.ResponseAdapter.models import AnyDisplaySection

if TYPE_CHECKING:
    from PyNast.ResponseAdapter.adapter.interfaces import IAdapterInput


class ISectionBuilder(ABC):
    """
    An abstract interface for a builder responsible for constructing a
    single, validated DisplaySection model from a V3 SectionConfig.

    This contract defines a two-step lifecycle:
    1. Configure the builder with a complete `SectionConfig` object.
    2. Build the final `DisplaySection`.
    """

    @abstractmethod
    def __init__(self, adapter_input: IAdapterInput, *args, **kwargs) -> None:
        """
        Initializes the builder with the required data context.
        """
        pass

    @abstractmethod
    def with_config(self, section_config: SectionConfig) -> "ISectionBuilder":
        """
        Configures the builder with the complete V3 section configuration.
        """
        pass

    @abstractmethod
    def build(self, *, validator_union: Type[AnyDisplaySection]) -> AnyDisplaySection:
        """
        Executes the full build process and validates against a dynamic union.

        Args:
            validator_union: The Pydantic Union type (or any Pydantic model) to
                             validate the final model against.

        Returns:
            A validated Pydantic model that is an instance of the validator_union.
        """
        pass

    @abstractmethod
    def reset(self) -> None:
        """
        Resets the builder's internal state to make it ready for a new build.
        """
        pass
