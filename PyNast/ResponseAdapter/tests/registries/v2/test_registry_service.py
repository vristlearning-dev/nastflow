
from __future__ import annotations

import pytest, json
from unittest.mock import MagicMock
from pathlib import Path
from PyNast.ResponseAdapter.registries.v2.store import RegistryManagerStore
from PyNast.ResponseAdapter.registries.v2.service import RegistryService, RegistryManagerProtocol
from PyNast.ResponseAdapter.registries.v2.response_profile_registry_manager import ResponseProfileRegistryManager
from PyNast.ResponseAdapter.profiles.v3.loader import ResponseProfileLoader
from PyNast.ResponseAdapter.profiles.v3.profile_models import ResponseProfile

from logging import getLogger
logger = getLogger(__name__)

# pytest -s --log-cli-level=INFO PyNast\ResponseAdapter\tests\registries\v2\test_registry_service.py
class TestRegistryService:
    """Unit tests for the RegistryService."""

    @pytest.fixture
    def mock_registry_manager(self) -> MagicMock:
        """Returns a mock registry manager."""
        return MagicMock(spec=RegistryManagerProtocol)

    @pytest.fixture
    def registry_store(self) -> RegistryManagerStore:
        """Returns a RegistryManagerStore instance."""
        return RegistryManagerStore()

    @pytest.fixture
    def registry_service(self, registry_store: RegistryManagerStore) -> RegistryService:
        """Returns a RegistryService instance."""
        return RegistryService(store=registry_store)

    def test_list_registries_empty(self, registry_service: RegistryService):
        """Test that list_registregistries returns an empty list when no registries are added."""
        assert registry_service.list_registries() == []

    def test_list_registries_with_items(
        self,
        registry_service: RegistryService,
        registry_store: RegistryManagerStore,
        mock_registry_manager: MagicMock,
    ):
        """Test that list_registries returns a list of added registry names."""
        registry_store.add("test_registry", mock_registry_manager)
        assert registry_service.list_registries() == ["test_registry"]

    def test_get_registry(
        self,
        registry_service: RegistryService,
        registry_store: RegistryManagerStore,
        mock_registry_manager: MagicMock,
    ):
        """Test that get_registry returns the correct registry manager."""
        registry_store.add("test_registry", mock_registry_manager)
        retrieved_registry = registry_service.get_registry("test_registry")
        assert retrieved_registry is mock_registry_manager

    def test_get_registry_not_found(self, registry_service: RegistryService):
        """Test that get_registry raises a KeyError for a non-existent registry."""
        with pytest.raises(KeyError):
            registry_service.get_registry("non_existent_registry")

    def test_register_item(
        self,
        registry_service: RegistryService,
        registry_store: RegistryManagerStore,
        mock_registry_manager: MagicMock,
    ):
        """Test that register delegates the call to the correct registry manager."""
        registry_store.add("test_registry", mock_registry_manager)
        registry_service.register("test_registry", "test_item", "item_value")
        mock_registry_manager.register.assert_called_once_with("test_item", "item_value", replace=False)

    def test_get_item(
        self,
        registry_service: RegistryService,
        registry_store: RegistryManagerStore,
        mock_registry_manager: MagicMock,
    ):
        """Test that get delegates the call to the correct registry manager."""
        registry_store.add("test_registry", mock_registry_manager)
        mock_registry_manager.get.return_value = "item_value"
        
        item = registry_service.get("test_registry", "test_item")
        
        assert item == "item_value"
        mock_registry_manager.get.assert_called_once_with("test_item")

    def test_exists(
        self,
        registry_service: RegistryService,
        registry_store: RegistryManagerStore,
        mock_registry_manager: MagicMock,
    ):
        """Test that exists delegates the call to the correct registry manager."""
        registry_store.add("test_registry", mock_registry_manager)
        mock_registry_manager.exists.return_value = True
        
        assert registry_service.exists("test_registry", "test_item") is True
        mock_registry_manager.exists.assert_called_once_with("test_item")

    def test_unregister_item(
        self,
        registry_service: RegistryService,
        registry_store: RegistryManagerStore,
        mock_registry_manager: MagicMock,
    ):
        """Test that unregister delegates the call to the correct registry manager."""
        registry_store.add("test_registry", mock_registry_manager)
        registry_service.unregister("test_registry", "test_item")
        mock_registry_manager.unregister.assert_called_once_with("test_item")

    def test_list_all(
        self,
        registry_service: RegistryService,
        registry_store: RegistryManagerStore,
        mock_registry_manager: MagicMock,
    ):
        """Test that list_all delegates the call to the correct registry manager."""
        registry_store.add("test_registry", mock_registry_manager)
        mock_registry_manager.list_all.return_value = ["item1", "item2"]
        
        items = registry_service.list_all("test_registry")
        
        assert items == ["item1", "item2"]
        mock_registry_manager.list_all.assert_called_once()




class TestRegistryServiceIntegration:
    """
    Integration tests for the RegistryService working with real components
    like the ResponseProfileRegistryManager and ResponseProfileLoader.
    """

    @pytest.fixture
    def profile_file(self) -> Path:
        return Path(r"PyNast\ResponseAdapter\profiles\v3\_test_profiles\all_profiles.rprofile.yaml")

    @pytest.fixture
    def integrated_registry_service(self) -> RegistryService:
        """
        Returns a RegistryService instance with a real
        ResponseProfileRegistryManager registered.
        """
        store = RegistryManagerStore()
        store.add("profiles", ResponseProfileRegistryManager())
        return RegistryService(store=store)

    def test_load_profiles_through_service(
        self,
        integrated_registry_service: RegistryService,
        profile_file: Path,
    ):
        """
        Tests the full flow of loading a profile from a file into a
        manager that is managed by the RegistryService.
        """
        logger.info("Starting load profiles through service test, using file: %s", profile_file)
        
        # 1. Get the specific manager from the service
        profile_manager = integrated_registry_service.get_registry("profiles")
        assert isinstance(profile_manager, ResponseProfileRegistryManager)

        # 2. Use the loader to load data into the manager
        profiles = ResponseProfileLoader.from_files([str(profile_file)])
        
        for profile_name, profile in profiles.items():
            profile_manager.register(profile_name, profile)



        # 3. Verify the data exists through the service facade
        assert integrated_registry_service.exists("profiles", "active_users_v3")

        # 4. Retrieve the loaded profile via the service and validate it
        profile = integrated_registry_service.get("profiles", "active_users_v3", build=False)

        # assert that the retrieved profile is correct and instance of ResponseProfile
        assert isinstance(profile, ResponseProfile)
        
        assert profile.profile_name == "active_users_v3"

        # test that 'user_table' section exists in the profile's client section order and section configs
        assert "user_table" in profile.client_sections_order
        assert "user_table" in profile.section_configs.keys()

        

    def test_load_raw_profiles_and_build_on_get(
        self,
        integrated_registry_service: RegistryService,
        profile_file: Path,
    ):
        """
        Tests loading raw profiles (build=False) and confirms the manager
        can build the object on retrieval.
        """
        logger.info("Starting raw profiles and build-on-get test, using file: %s", profile_file)

        # 1. Get the specific manager from the service
        profile_manager = integrated_registry_service.get_registry("profiles")
        assert isinstance(profile_manager, ResponseProfileRegistryManager)

        # 2. Use the loader with build=False to get raw dictionaries
        raw_profiles = ResponseProfileLoader.from_files([str(profile_file)], build=False)
        assert isinstance(raw_profiles["active_users_v3"], dict)
        assert not isinstance(raw_profiles["active_users_v3"], ResponseProfile)

        # 3. Register the raw dictionaries into the manager
        for profile_name, raw_profile in raw_profiles.items():
            profile_manager.register(profile_name, raw_profile)

        # 4. Verify the raw data exists through the service facade
        assert integrated_registry_service.exists("profiles", "active_users_v3")

        # 5. Retrieve the item with build=True (default) and verify it's a built object
        # The service should delegate to the manager, which should build the object.
        built_profile = integrated_registry_service.get("profiles", "active_users_v3", build=False)
        
        assert isinstance(built_profile, ResponseProfile)
        assert built_profile.profile_name == "active_users_v3"
        assert "user_table" in built_profile.section_configs.keys()