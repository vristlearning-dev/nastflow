"""
Unit Tests for the Response Adapter "Consistent Contract"


This file tests two main components:
1.  `ResponseAdapterContext`: The Proxy object that adapts the new
    (InternalResponse, ResponseContext) data to the "legacy" IAdapterInput
    interface.
2.  `ProfileFetcher`: The component from `adapter.py` that is now
    driven by the `ResponseAdapterContext` proxy.

# Pytest -s --log-cli-level=INFO PyNast\\ResponseAdapter\\tests\\test_profile_fetcher.py

"""

import pytest
from unittest.mock import Mock, MagicMock
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from pydantic import BaseModel

# --- Import Actual Project Dependencies ---
# All placeholders have been removed and replaced with
# imports from our refactored modules.

# From adapter_contract.py
from PyNast.ResponseAdapter.adapter.adapter import ProfileFetcher
from PyNast.ResponseAdapter.adapter.context import ResponseAdapterContext
from PyNast.ResponseAdapter.adapter.interfaces import IAdapterInput

# From internal.py
from PyNast.ResponseAdapter.models import (
    InternalPayload,
    GenericPayload,
    ErrorDetails,
    InternalSuccessResponse,
    InternalErrorResponse,
    InternalResponse,
)

# From response_builder.py
from PyNast.ResponseAdapter.builders.response_orchestration.response_builder import (
    ResponseContext,
)

# From other project modules
from PyNast.ResponseAdapter.profiles import ResponseProfile
from PyNast.ResponseAdapter.exceptions import (
    ProfileNotFoundError,
    InvalidProfileDefinitionError,
)


dummy_card_profile = {
    "profile_name": "DUMMY_CARD_PROFILE",
    "version": "1.0",
    "client_sections_order": ["card_view"],
    "section_configs": {
        "card_view": {
            "section_name": "card_view",
            "resolver": {
                "resolver_name": "ResponseResolver",
                "resolver_mode": "sync",
                "resolver_kwargs": {}
            },
            "data_source": {
                "input_type": "dict",  # From old profile 'CommandOutputType.LIST'
                "output_type": "dict", # Assuming a schema for cards
                "source": "response",
                "path": "self.cards" # From old profile
            },
            "schema": {
                "schema_id": "card_schema_id", # Placeholder
                "schema_name": "card_schema", # Logical name for this section
                "schema_class": None, # Placeholder
                "details": {}, # Placeholder
                "fields": {}, # Placeholder
                "data_field": "cards", # Logical name for this section
                "flags": {}, # Placeholder
                "metadata": {"title": "Summary Cards"}, # From old profile
            },
            "view": {
                "view_class": None, # Placeholder
                "factory_name": "section_factory", # From new format
                "section_name": "card_view", # From old profile
                "description": "A view of summary cards.", # From old profile
                "metadata": {"source": "dummy_profile"} # Updated metadata
            }
        }
    }
}

# --- Test Fixture Helpers ---

def create_mock_success_context() -> ResponseAdapterContext:
    """
    Helper to create a standard success-case proxy
    using the new, self-contained InternalResponse.
    
    This function no longer creates a ResponseContext.
    """
    # 1. Create the self-contained InternalSuccessResponse.
    #    All metadata (action_name, response_profile)
    #    is now part of this single object.
    payload = GenericPayload(data={"foo": "bar"})
    
    internal_response = InternalSuccessResponse(
        message="Operation was a success",  # The top-level message
        payload=payload,
        metadata={
            "action_name": "test_op", 
            "response_profile": "success_profile",
            "internal_key": 123,
            "correlation_id": "corr-id-success"
        }
    )
    
    # 2. Return the wrapped proxy object
    return ResponseAdapterContext(internal_response)


def create_mock_error_context() -> ResponseAdapterContext:
    """
    Helper to create a standard error-case proxy
    using the new, self-contained InternalResponse.
    
    This function no longer creates a ResponseContext.
    """
    # 1. Create the self-contained InternalErrorResponse
    error_details = ErrorDetails(
        message="A test error occurred",
        code="TEST_ERR_123",
        error_type="TestError",
        severity="CRITICAL",
        action_name="test_op" # action_name can be in ErrorDetails
    )
    
    internal_response = InternalErrorResponse(
        error=error_details,
        metadata={
            # Or metadata can be the primary source for action_name/profile
            "action_name": "test_op", 
            "response_profile": "error_profile",
            "internal_key": 456,
            "correlation_id": "corr-id-error"
        }
    )
    
    # 2. Return the wrapped proxy object
    return ResponseAdapterContext(internal_response)



# ==================================================================
# --- Pytest Test Classes ---
# (These test classes are unchanged, but now run against real code)
# ==================================================================

class TestResponseAdapterContext:
    """
    Tests the Proxy object (`ResponseAdapterContext`) to ensure it
    correctly adapts the new Pydantic models to the "Consistent Contract"
    (`IAdapterInput`) expected by the adapter.py engine.
    """

    def test_success_scenario(self):
        """
        Tests that the proxy correctly represents a success response.
        """
        # Arrange
        proxy = create_mock_success_context()

        # Act & Assert
        assert proxy.is_error() is False
        assert proxy.message == "Operation was a success"
        assert isinstance(proxy.internal_payload, GenericPayload)
        assert proxy.internal_payload.data["foo"] == "bar"
        assert proxy.get_error_data() == {}
        
        # Test metadata merging (context overrides internal)
        assert proxy.metadata["internal_key"] == 123
        assert proxy.metadata["action_name"] == "test_op"
        assert proxy.metadata["response_profile"] == "success_profile"

    def test_error_scenario(self):
        """
        Tests that the proxy correctly represents an error response.
        """
        # Arrange
        proxy = create_mock_error_context()

        # Act
        error_data = proxy.get_error_data()

        # Assert
        assert proxy.is_error() is True
        assert proxy.message == "A test error occurred" # Message comes from context
        assert proxy.internal_payload is None
        
        # Test error data adaptation
        assert error_data["status"] == "error"
        assert error_data["code"] == "TEST_ERR_123"
        assert error_data["message"] == "A test error occurred"
        assert error_data["severity"] == "CRITICAL"
        
        # Test metadata merging
        assert proxy.metadata["internal_key"] == 456
        assert proxy.metadata["action_name"] == "test_op"

class TestProfileFetcher:
    """
    Tests the `ProfileFetcher` component from `adapter.py`
    to ensure it works with the new `IAdapterInput` proxy
    (which is now driven *only* by InternalResponse).
    """

    def setup_method(self):
        """
        Set up a fresh mock registry for each test.
        """
        self.mock_registry = Mock()
        self.mock_profile = ResponseProfile(**dummy_card_profile)
        self.mock_registry.get.return_value = self.mock_profile
        
        # Create the component under test
        self.fetcher = ProfileFetcher(self.mock_registry)

    def test_fetch_profile_success(self):
        """
        Tests the happy path where a profile name is found in
        the proxy's metadata and exists in the registry.
        """
        # Arrange
        # This helper now returns the correctly refactored proxy
        proxy = create_mock_success_context() 
        proxy.metadata["response_profile"] = "DUMMY_CARD_PROFILE"
        
        # Set up the mock registry to return a specific profile
      
        
        # Act
        profile = self.fetcher.fetch_profile(proxy)
        
        # Assert
        # The fetcher reads proxy.metadata, which now correctly
        # points to internal_response.metadata
        self.mock_registry.get.assert_called_once_with("DUMMY_CARD_PROFILE")
        assert profile == self.mock_profile
        assert profile.profile_name == "DUMMY_CARD_PROFILE"

    def test_fetch_profile_missing_name(self):
        """
        Tests that a `ProfileConfigurationError` is raised if
        the 'response_profile' key is missing from the metadata.
        """
        # Arrange
        # Create an InternalResponse with empty metadata
        internal_res = InternalSuccessResponse(
            message="Hi", 
            metadata={}, # No 'response_profile' key
            payload=GenericPayload()
        )
        proxy_with_no_profile = ResponseAdapterContext(internal_res)

        # Act & Assert
        with pytest.raises(ProfileNotFoundError) as exc_info:
            self.fetcher.fetch_profile(proxy_with_no_profile)
            
        assert "profile '<missing>'" in str(exc_info.value).lower()
        self.mock_registry.get.assert_not_called()

    def test_fetch_profile_registry_error(self):
        """
        Tests that a `ResolverConfigurationError` is raised if
        the registry itself throws an exception (e.g., profile not found).
        """
        # Arrange
        # Configure the mock registry to raise an error
        self.mock_registry.get.side_effect = KeyError("Profile 'bad_profile' not found in registry")
        
        # Create an InternalResponse with the bad profile name
        internal_res = InternalSuccessResponse(
            message="Hi", 
            metadata={"response_profile": "bad_profile"},
            payload=GenericPayload()
        )
        proxy = ResponseAdapterContext(internal_res)

        # Act & Assert
        with pytest.raises(ProfileNotFoundError) as exc_info:
            self.fetcher.fetch_profile(proxy)
            
        assert "response profile 'bad_profile' could not be found" in str(exc_info.value)
        self.mock_registry.get.assert_called_once_with("bad_profile")

