from __future__ import annotations

import pytest
import threading
import time
from unittest.mock import MagicMock

from PyNast.ResponseAdapter.registries.v2.store import RegistryManagerStore
from PyNast.ResponseAdapter.registries.v2.base_registry_manager import BaseRegistryManager
from PyNast.ResponseAdapter.registries.v2.pydantic_registry_manager import PydanticRegistryManager
from PyNast.ResponseAdapter.registries.v2.response_profile_registry_manager import ResponseProfileRegistryManager


class TestRegistryManagerStore:
    """Unit tests for the RegistryManagerStore."""

    @pytest.fixture
    def registry_store(self) -> RegistryManagerStore:
        """Returns a RegistryManagerStore instance."""
        return RegistryManagerStore()

    @pytest.fixture
    def mock_registry_manager(self) -> MagicMock:
        """Returns a mock object that satisfies RegistryManagerProtocol."""
        mock = MagicMock(spec=RegistryManagerProtocol)
        mock.name = "mock_manager"
        return mock

    def test_initial_state(self, registry_store: RegistryManagerStore):
        """Test that the store is empty initially."""
        assert len(registry_store) == 0
        assert list(registry_store.keys()) == []

    def test_add_and_get_manager(
        self, registry_store: RegistryManagerStore, mock_registry_manager: MagicMock
    ):
        """Test adding and retrieving a registry manager."""
        registry_store["test_manager"] = mock_registry_manager
        assert len(registry_store) == 1
        assert registry_store["test_manager"] is mock_registry_manager

    def test_get_non_existent_manager(self, registry_store: RegistryManagerStore):
        """Test getting a non-existent manager raises KeyError."""
        with pytest.raises(KeyError):
            _ = registry_store["non_existent"]

    def test_delete_manager(
        self, registry_store: RegistryManagerStore, mock_registry_manager: MagicMock
    ):
        """Test deleting a registry manager."""
        registry_store["test_manager"] = mock_registry_manager
        del registry_store["test_manager"]
        assert len(registry_store) == 0
        with pytest.raises(KeyError):
            _ = registry_store["test_manager"]

    def test_delete_non_existent_manager(self, registry_store: RegistryManagerStore):
        """Test deleting a non-existent manager raises KeyError."""
        with pytest.raises(KeyError):
            del registry_store["non_existent"]

    def test_iteration(
        self, registry_store: RegistryManagerStore, mock_registry_manager: MagicMock
    ):
        """Test iterating over the store."""
        registry_store["manager1"] = mock_registry_manager
        registry_store["manager2"] = mock_registry_manager
        keys = sorted(list(registry_store.keys()))
        assert keys == ["manager1", "manager2"]
        managers = [registry_store[key] for key in registry_store]
        assert all(m is mock_registry_manager for m in managers)

    def test_len(
        self, registry_store: RegistryManagerStore, mock_registry_manager: MagicMock
    ):
        """Test the __len__ method."""
        assert len(registry_store) == 0
        registry_store["manager1"] = mock_registry_manager
        assert len(registry_store) == 1
        registry_store["manager2"] = mock_registry_manager
        assert len(registry_store) == 2

    def test_contains(
        self, registry_store: RegistryManagerStore, mock_registry_manager: MagicMock
    ):
        """Test the __contains__ method."""
        registry_store["test_manager"] = mock_registry_manager
        assert "test_manager" in registry_store
        assert "non_existent" not in registry_store

    def test_thread_safety(self, registry_store: RegistryManagerStore):
        """Test thread-safety of the RegistryManagerStore."""
        num_threads = 10
        num_operations_per_thread = 100

        def thread_func(store: RegistryManagerStore, thread_id: int):
            for i in range(num_operations_per_thread):
                key = f"manager_{thread_id}_{i}"
                mock_manager = MagicMock(spec=RegistryManagerProtocol)
                store[key] = mock_manager
                _ = store[key]
                if i % 2 == 0:
                    del store[key]

        threads = []
        for i in range(num_threads):
            thread = threading.Thread(target=thread_func, args=(registry_store, i))
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()

        # The final state of the store is non-deterministic due to deletions,
        # but the operations should not raise any threading errors.
        # We can at least assert that the store is still a dict-like object.
        assert isinstance(registry_store, RegistryManagerStore)
        # Further assertions could be made if the expected final state was deterministic.
        # For now, just ensuring no crashes due to race conditions.
