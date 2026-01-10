import pytest
from unittest.mock import Mock

from PyNast.ResponseAdapter.registries.v2.base_registry_manager import (
    BaseRegistryManager,
    FactoryEntry
)

# =============================================================
# Tests for FactoryEntry
# =============================================================
class TestFactoryEntry:
    """
    Test suite for the FactoryEntry dataclass to ensure its `build` method
    correctly invokes the factory with various argument combinations.
    """

    def test_build_with_payload_only(self):
        """Verify factory is called with payload as the first positional arg."""
        mock_factory = Mock(return_value="built_with_payload")
        entry = FactoryEntry(factory=mock_factory, payload="test_payload")
        
        result = entry.build()

        assert result == "built_with_payload"
        mock_factory.assert_called_once_with("test_payload")

    def test_build_with_all_args(self):
        """Verify factory is called with payload, *args, and **kwargs."""
        mock_factory = Mock(return_value="built_with_all")
        entry = FactoryEntry(
            factory=mock_factory,
            payload="payload_val",
            args=["arg1", "arg2"],
            kwargs={"kwarg1": "val1"}
        )

        result = entry.build()

        assert result == "built_with_all"
        mock_factory.assert_called_once_with("payload_val", "arg1", "arg2", kwarg1="val1")

    def test_build_without_payload(self):
        """Verify factory is called with only *args and **kwargs."""
        mock_factory = Mock(return_value="built_without_payload")
        entry = FactoryEntry(
            factory=mock_factory,
            args=["arg1"],
            kwargs={"kwarg1": "val1"}
        )

        result = entry.build()

        assert result == "built_without_payload"
        mock_factory.assert_called_once_with("arg1", kwarg1="val1")

# =============================================================
# Tests for BaseRegistryManager
# =============================================================
class SimpleRegistry(BaseRegistryManager[str, str]):
    """A concrete implementation of BaseRegistryManager for testing."""
    pass

@pytest.fixture
def registry() -> SimpleRegistry:
    """Pytest fixture to provide a fresh, empty SimpleRegistry for each test."""
    return SimpleRegistry()

@pytest.mark.usefixtures("registry")
class TestBaseRegistryManager:
    """
    Test suite for the core functionality of the BaseRegistryManager using
    a simple key-value storage pattern.
    """

    def test_register_and_get_item(self, registry: SimpleRegistry):
        """Verify a simple item can be registered and retrieved."""
        registry.register("key1", "value1")
        assert registry.get("key1") == "value1"

    def test_register_raises_on_duplicate(self, registry: SimpleRegistry):
        """Verify that registering a duplicate key raises KeyError by default."""
        registry.register("key1", "value1")
        with pytest.raises(KeyError, match="'key1' is already registered"):
            registry.register("key1", "value2")

    def test_register_replaces_if_flag_is_set(self, registry: SimpleRegistry):
        """Verify that `replace=True` allows overwriting an existing item."""
        registry.register("key1", "value1")
        registry.register("key1", "value2", replace=True)
        assert registry.get("key1") == "value2"

    def test_get_raises_if_not_found(self, registry: SimpleRegistry):
        """Verify that getting a non-existent key raises KeyError by default."""
        with pytest.raises(KeyError, match="'not_found_key' not found in registry"):
            registry.get("not_found_key")

    def test_exists_method(self, registry: SimpleRegistry):
        """Test the `exists` method for both existing and non-existing keys."""
        assert not registry.exists("key1")
        registry.register("key1", "value1")
        assert registry.exists("key1")

    def test_unregister_removes_item(self, registry: SimpleRegistry):
        """Test that `unregister` successfully removes an item."""
        registry.register("key1", "value1")
        assert registry.exists("key1")
        
        registry.unregister("key1")
        assert not registry.exists("key1")

    def test_unregister_raises_if_not_found(self, registry: SimpleRegistry):
        """Verify that unregistering a non-existent key raises KeyError."""
        with pytest.raises(KeyError, match="'not_found_key' not found in registry"):
            registry.unregister("not_found_key")
