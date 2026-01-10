import pytest
from unittest.mock import Mock
from pydantic import BaseModel

from PyNast.ResponseAdapter.registries.v2.pydantic_registry_manager import (
    PydanticRegistryManager
)

# =============================================================
# Mock Pydantic Models and Factories for Testing
# =============================================================

class MyPydanticModel(BaseModel):
    """A valid Pydantic model for testing."""
    x: int
    y: str

class NotAPydanticModel:
    """A plain class that is NOT a Pydantic model."""
    pass

def valid_factory(payload: dict) -> MyPydanticModel:
    """A factory that correctly returns a BaseModel subclass."""
    return MyPydanticModel(**payload)

def invalid_factory(payload: dict) -> NotAPydanticModel:
    """A factory that returns an object that is not a BaseModel subclass."""
    return NotAPydanticModel()

# =============================================================
# Pytest Fixture for the Registry
# =============================================================

@pytest.fixture
def registry() -> PydanticRegistryManager:
    """Provides a fresh instance of the PydanticRegistryManager for each test."""
    return PydanticRegistryManager()

# =============================================================
# Tests for PydanticRegistryManager
# =============================================================

class TestPydanticRegistryManager:
    """
    Test suite for the PydanticRegistryManager, focusing on its specialized
    logic for handling Pydantic models.
    """

    def test_register_and_get_valid_pydantic_model(self, registry: PydanticRegistryManager):
        """
        Verify that a valid factory returning a Pydantic model can be
        registered and the built object retrieved.
        """
        payload = {"x": 1, "y": "hello"}
        registry.register("my_model", item_or_factory=valid_factory, payload=payload)

        # Get the built instance
        model_instance = registry.get("my_model", build=True)

        assert isinstance(model_instance, MyPydanticModel)
        assert model_instance.x == 1
        assert model_instance.y == "hello"

    # 
    def test_register_raises_type_error_for_invalid_factory(self, registry: PydanticRegistryManager):
        """
        Verify that `register` raises a TypeError if the factory does not
        return a BaseModel subclass, thanks to `assert_valid_factory`.
        """
        with pytest.raises(TypeError, match="Factory does not conform to required signature"):
            registry.register("invalid_model", item_or_factory=invalid_factory, payload={})

    def test_get_builds_correct_pydantic_type(self, registry: PydanticRegistryManager):
        """
        Ensures the `get` method returns a fully functional Pydantic model.
        """
        registry.register("my_model", item_or_factory=valid_factory, payload={"x": 10, "y": "world"})
        
        instance = registry.get("my_model")

        # Verify it's a real Pydantic model with its methods
        assert instance.model_dump() == {"x": 10, "y": "world"}

    def test_raises_specialized_key_error_on_duplicate(self, registry: PydanticRegistryManager):
        """
        Test that the overridden error handler raises a KeyError with a
        Pydantic-specific message.
        """
        registry.register("my_model", item_or_factory=valid_factory, payload={})
        
        with pytest.raises(KeyError, match="Pydantic Model 'my_model' already exists in registry"):
            registry.register("my_model", item_or_factory=valid_factory, payload={})

    def test_raises_specialized_key_error_on_not_found(self, registry: PydanticRegistryManager):
        """
        Test that `get` raises a KeyError with a Pydantic-specific message
        if an item is not found.
        """
        with pytest.raises(KeyError, match="Pydantic Model 'not_found' not found in registry"):
            registry.get("not_found")
