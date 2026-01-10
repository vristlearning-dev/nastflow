import pytest
from unittest.mock import Mock
from pydantic import BaseModel

from PyNast.ResponseAdapter.registries.v2.response_profile_registry_manager import (
    ResponseProfileRegistryManager
)
from PyNast.ResponseAdapter.exc import exc as app_exc
from PyNast.ResponseAdapter.exc import exc_enum as enums

# =============================================================
# Mock Pydantic Models and Factories for Testing
# =============================================================

class MockResponseProfile(BaseModel):
    """A simple Pydantic model to represent a built response profile."""
    name: str
    version: str = "1.0"

def mock_profile_factory(payload: dict) -> MockResponseProfile:
    """A simple factory function for testing."""
    return MockResponseProfile(**payload)

# =============================================================
# Pytest Fixture for the Registry
# =============================================================
from PyNast.ResponseAdapter.registries.v2.base_registry_manager import assert_factory_returns


@pytest.fixture
def registry_manager() -> ResponseProfileRegistryManager:
    """Provides a fresh instance of the ResponseProfileRegistryManager for each test."""
    return ResponseProfileRegistryManager(
        # factory_validator=lambda factory: assert_factory_returns(factory, MockResponseProfile)
    )

# =============================================================
# Tests for ResponseProfileRegistryManager
# =============================================================

class TestResponseProfileRegistryManager:
    """
    Test suite for the factory-based logic of ResponseProfileRegistryManager,
    including lazy-loading, caching, the `build` flag, and V3 exception handling.
    """

    def test_register_and_get_with_build(self, registry_manager: ResponseProfileRegistryManager):
        """Verify an item is lazily built on the first `get` call."""
        profile_name = "test_profile"
        profile_payload = {"name": profile_name}
        mock_factory = Mock(wraps=mock_profile_factory)

        registry_manager.register(
            profile_name,
            item_or_factory=mock_factory,
            payload=profile_payload
        )

        mock_factory.assert_not_called()
        profile_instance = registry_manager.get(profile_name)

        mock_factory.assert_called_once_with(profile_payload)
        assert isinstance(profile_instance, MockResponseProfile)
        assert profile_instance.name == profile_name

    def test_get_returns_cached_instance(self, registry_manager: ResponseProfileRegistryManager):
        """Verify that subsequent `get` calls return the cached instance."""
        profile_name = "test_profile"
        mock_factory = Mock(wraps=mock_profile_factory)
        registry_manager.register(profile_name, item_or_factory=mock_factory, payload={"name": profile_name})

        instance1 = registry_manager.get(profile_name)
        mock_factory.assert_called_once()

        instance2 = registry_manager.get(profile_name)
        mock_factory.assert_called_once()

        assert instance1 is instance2

    def test_get_with_build_false(self, registry_manager: ResponseProfileRegistryManager):
        """Verify `get(build=False)` returns the raw FactoryEntry DTO."""
        profile_name = "test_profile"
        profile_payload = {"name": profile_name}
        mock_factory = Mock(wraps=mock_profile_factory)
        registry_manager.register(profile_name, item_or_factory=mock_factory, payload=profile_payload)
        
        factory_entry = registry_manager.get(profile_name, build=False)

        mock_factory.assert_not_called()
        assert factory_entry.factory == mock_factory
        assert factory_entry.payload == profile_payload

    def test_force_refresh_rebuilds_instance(self, registry_manager: ResponseProfileRegistryManager):
        """Verify `force_refresh=True` bypasses the cache and rebuilds."""
        profile_name = "test_profile"
        mock_factory = Mock(wraps=mock_profile_factory)
        registry_manager.register(profile_name, item_or_factory=mock_factory, payload={"name": profile_name})

        instance1 = registry_manager.get(profile_name)
        mock_factory.assert_called_once()

        instance2 = registry_manager.get(profile_name, force_refresh=True)
        assert mock_factory.call_count == 2
        assert instance1 is not instance2
        assert isinstance(instance2, MockResponseProfile)

    def test_raises_v3_exception_on_duplicate(self, registry_manager: ResponseProfileRegistryManager):
        """Test that the overridden error handler raises the correct V3 exception."""
        registry_manager.register("test_profile", item_or_factory=mock_profile_factory, payload={})
        
        with pytest.raises(app_exc.ProfileRegistryError) as exc_info:
            registry_manager.register("test_profile", item_or_factory=mock_profile_factory, payload={})
        
        assert exc_info.value.code_enum == enums.ProfileRegistryCode.PROFILE_ALREADY_REGISTERED

    def test_raises_v3_exception_on_not_found(self, registry_manager: ResponseProfileRegistryManager):
        """Test that `get` raises the correct V3 exception if an item is not found."""
        with pytest.raises(app_exc.ProfileRegistryError) as exc_info:
            registry_manager.get("non_existent_profile")
            
        assert exc_info.value.code_enum == enums.ProfileRegistryCode.PROFILE_NOT_FOUND

    def test_valid_factory_passes_validation_on_get(self, registry_manager: ResponseProfileRegistryManager):
        """
        Verify that a factory with a valid return type passes validation
        and the item is built successfully.
        """
        profile_name = "valid_factory_profile"
        profile_payload = {"name": profile_name}
        
        # This factory is valid for MockResponseProfile
        valid_factory = Mock(wraps=mock_profile_factory) 

        registry_manager.register(
            profile_name,
            item_or_factory=mock_profile_factory,
            payload=profile_payload
        )

        # Should not raise any error
        profile_instance = registry_manager.get(profile_name)
        assert isinstance(profile_instance, MockResponseProfile)
        assert profile_instance.name == profile_name
        # valid_factory.assert_called_once_with(profile_payload)


    def test_invalid_factory_raises_type_error_on_get(self, registry_manager: ResponseProfileRegistryManager):
        """
        Verify that a factory with an invalid return type raises a TypeError
        during the `get` operation due to the factory_validator.
        """
        profile_name = "invalid_factory_profile"
        
        def invalid_factory_no_return_type(payload: dict): # Missing return type hint
            return "This is not a MockResponseProfile"

        def invalid_factory_wrong_return_type(payload: dict) -> str: # Wrong return type hint
            return "This is also not a MockResponseProfile"

        # Test case 1: Factory with missing return type annotation
        registry_manager.register(
            profile_name + "_no_type",
            item_or_factory=invalid_factory_no_return_type,
            payload={"name": "no_type"}
        )
        with pytest.raises(TypeError, match="must have an explicit return type annotation"):
            registry_manager.get(profile_name + "_no_type")
        
        # Test case 2: Factory with incorrect return type annotation
        registry_manager.register(
            profile_name + "_wrong_type",
            item_or_factory=invalid_factory_wrong_return_type,
            payload={"name": "wrong_type"}
        )
        with pytest.raises(TypeError, match="not a subclass of 'MockResponseProfile'"):
            registry_manager.get(profile_name + "_wrong_type")
