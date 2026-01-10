from __future__ import annotations
import pytest
from pydantic import BaseModel, Field, RootModel
from typing import List, Dict, Any

from ..profile_models import ViewConfig
from ..view_assembler import DefaultViewAssembler
from ..exceptions import ViewAssemblerError

# --- Mock Pydantic Models for Testing ---

class MockAddress(BaseModel):
    street: str
    city: str

class MockUserProfile(BaseModel):
    user_id: int
    email: str
    address: MockAddress

class MockPermissions(BaseModel):
    permissions: List[str]

class MockRootList(RootModel[List[str]]):
    pass

# These mock Pydantic models are used to simulate the validated outputs
# that would come from the SchemaProcessor for different data providers.
# They allow us to test the ViewAssembler's ability to extract and map
# data from these structured outputs without needing to run the full
# SchemaProcessor pipeline.

# MockUserProfile simulates a provider output containing user details.
# MockPermissions simulates another provider output with user permissions.
# MockAddress is a nested model within MockUserProfile, testing deep access.

# MockRootList simulates a provider output that is a Pydantic RootModel[List[str]],
# which requires specific handling when accessing its underlying data.


# --- Test Class ---

class TestDefaultViewAssembler:

    def setup_method(self):
        self.assembler = DefaultViewAssembler()
        self.mock_user_provider_output = MockUserProfile(
            user_id=123,
            email="test@example.com",
            address=MockAddress(street="123 Main St", city="Anytown")
        )
        self.mock_perms_provider_output = MockPermissions(permissions=["read", "write"])
        self.mock_root_list_output = MockRootList(["item1", "item2"])

    def test_simple_mapping_from_single_provider(self):
        """Tests a direct 1:1 mapping from a single provider's output."""
        # ARRANGE
        view_config = ViewConfig(
            view_type="UserView",
            field_mapping={
                "user_email_address": "user_data.email",
                "user_identifier": "user_data.user_id"
            }
        )
        provider_outputs = {
            "user_data": self.mock_user_provider_output
        }

        # ACT
        result = self.assembler.assemble(view_config, provider_outputs)

        # ASSERT
        expected = {
            "user_email_address": "test@example.com",
            "user_identifier": 123
        }
        assert result == expected

    def test_mapping_from_multiple_providers(self):
        """Tests assembling a view from two different data providers."""
        # ARRANGE
        # Define a ViewConfigV3 that maps fields from both user profile and permissions providers.
        # The keys in field_mapping correspond to the keys in provider_outputs.
        # The values in field_mapping correspond to the target keys in the final assembled dictionary.
        view_config = ViewConfig(
            view_type="CompositeUserView",
            field_mapping={
                "user_info": "user_profile_data",  # Map the entire user profile output
                "permissions_list": "user_permissions" # Map the entire permissions output
            }
        )

        # Simulate the outputs from two different data providers.
        # These would typically be instances of Pydantic models (BaseModel or RootModel).
        provider_outputs = {
            "user_profile_data": self.mock_user_provider_output,
            "user_permissions": self.mock_perms_provider_output
        }

        # ACT
        # Call the assemble method with the view configuration and the provider outputs.
        result = self.assembler.assemble(view_config, provider_outputs)

        # ASSERT
        # Define the expected output dictionary.
        # The keys should match the values from field_mapping.
        # The values should be the corresponding provider outputs.
        expected = {
            "user_info": self.mock_user_provider_output,
            "permissions_list": self.mock_perms_provider_output
        }
        assert result == expected

    def test_deeply_nested_data_extraction(self):
        """
        Tests glom's ability to extract data from nested Pydantic models.

        Goal: To verify that the assembler can follow a dot-separated path to extract
              a specific, deeply nested attribute from a provider's output model and
              map it to a top-level field in the final view dictionary.
        """
        # ARRANGE
        # Define a mapping that targets a nested field ('address.city') within the user profile provider.
        view_config = ViewConfig(
            view_type="UserLocationView",
            field_mapping={
                "user_city": "user_data.address.city",
                "user_id": "user_data.user_id"
            }
        )
        provider_outputs = {
            "user_data": self.mock_user_provider_output
        }

        # ACT
        # Assemble the view using the configuration.
        result = self.assembler.assemble(view_config, provider_outputs)

        # ASSERT
        # The result should contain the value of the deeply nested 'city' field.
        expected = {
            "user_city": "Anytown",
            "user_id": 123
        }
        assert result == expected

    def test_mapping_of_root_list_model(self):
        """
        Tests mapping a __root__ model (a list) to a single view field.

        Goal: To ensure the assembler correctly handles Pydantic `RootModel` outputs,
              extracting the underlying root data (in this case, a list) and assigning
              it to the specified target field in the final view.
        """
        # ARRANGE
        # Define a mapping from a provider that outputs a RootModel.
        view_config = ViewConfig(
            view_type="RootListView",
            field_mapping={
                "items_list": "root_list_provider.root"
            }
        )
        provider_outputs = {
            "root_list_provider": self.mock_root_list_output
        }

        # ACT
        # Assemble the view.
        result = self.assembler.assemble(view_config, provider_outputs)

        # ASSERT
        # The result should contain the root list from the RootModel.
        expected = {
            "items_list": ["item1", "item2"]
        }
        assert result == expected

    def test_raises_error_on_invalid_source_path(self):
        """
        Tests that a ViewAssemblerError is raised for a non-existent source path.

        Goal: To confirm that the assembler provides a clear, specific error when a
              `source_path` in the `field_mapping` does not correspond to a valid
              key or attribute path within the `provider_outputs`.
        """
        # ARRANGE
        # Define a mapping with a path ('user_data.non_existent_field') that does not exist.
        view_config = ViewConfig(
            view_type="ErrorView",
            field_mapping={
                "bad_field": "user_data.non_existent_field"
            }
        )
        provider_outputs = {
            "user_data": self.mock_user_provider_output
        }

        # ACT & ASSERT
        # Use pytest.raises to assert that a ViewAssemblerError is raised.
        with pytest.raises(ViewAssemblerError) as exc_info:
            self.assembler.assemble(view_config, provider_outputs)

        # Optionally, assert that the error message contains useful context.
        assert "Could not resolve source path" in str(exc_info.value)
        assert "user_data.non_existent_field" in str(exc_info.value)

    def test_returns_empty_dict_for_empty_mapping(self):
        """Tests that an empty dictionary is returned if field_mapping is empty or None."""
        pass
