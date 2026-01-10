"""
test_response_adapter_integration.py

Integration tests for the ResponseAdapter component.

These tests use the fixtures and mock data from `mock_setup2.py` to verify
the orchestration logic of the ResponseAdapter, ensuring it correctly
interacts with its dependencies for various scenarios.
"""
import pytest
from unittest.mock import MagicMock

# Import fixtures, mock data, and mock helpers from the setup file
from .mock_setup2 import (
    response_adapter_fixture,
    mock_profile_fetcher_fixture,
    mock_section_assembler_fixture,
    metadata_enricher_fixture,
    error_translator_fixture,
    MockAdapterInput,
    USER_PROFILE_V3,
)

# Import Pydantic models for type assertions
from PyNast.ResponseAdapter.models import (
    ClientSuccessResponse,
    ClientErrorResponse,
)

# Import exceptions for testing failure paths
from PyNast.ResponseAdapter.exc import exc


class TestResponseAdapterIntegration:
    """
    Test suite for the ResponseAdapter's orchestration logic.
    """

    def test_transform_to_client_view_success_path(
        self,
        response_adapter_fixture,
        mock_profile_fetcher_fixture,
        mock_section_assembler_fixture,
        metadata_enricher_fixture,
        mocker # pytest-mock provides the mocker fixture
    ):
        """
        Tests the end-to-end success path of the ResponseAdapter.

        Verifies that:
        1. All dependencies are called in the correct order with the right arguments.
        2. The final result is a validated `ClientSuccessResponse`.
        3. The error translation path is not taken.
        """
        # --- Arrange ---
        # Import the Pydantic models we'll use for the valid section
        from .mock_setup2 import UserSummaryView, UserProfileSchema

        # Configure the mock ProfileFetcher to return our real test profile
        mock_profile_fetcher_fixture.fetch_profile.return_value = USER_PROFILE_V3

        # Configure the mock SectionAssembler to return a valid Pydantic model
        # This is the key to fixing the ValidationError
        valid_section = UserSummaryView(
            view_type='user_summary_view',
            title='Test Title',
            summary=UserProfileSchema(id='u1', name='Test', email='t@t.com', theme='dark', title='Sub-Title')
        )
        mock_section_assembler_fixture.assemble_sections.return_value = [valid_section]

        # We can spy on the real enricher instance to verify it was called
        enrich_spy = mocker.spy(metadata_enricher_fixture, 'enrich')

        # Create the input for the adapter
        mock_metadata = {"response_profile": USER_PROFILE_V3.profile_name, "correlation_id": "test-corr-id"}
        mock_message = "Operation was successful."
        mock_adapter_input = MockAdapterInput(
            metadata=mock_metadata,
            is_error_flag=False,
            message=mock_message,
        )

        # --- Act ---
        result = response_adapter_fixture.transform_to_client_view(mock_adapter_input)

        # --- Assert ---
        # 1. Verify the final output is a success response
        assert isinstance(result, ClientSuccessResponse)
        assert result.message == mock_message
        assert result.metadata.profile_name == USER_PROFILE_V3.profile_name
        # The real enricher will not find a default_next_action in this profile
        assert result.action_name == "unknown"
        # The mock assembler returns one section by default
        assert len(result.display) == 1

        # 2. Verify the orchestration flow by checking calls to our mocks/spies
        mock_profile_fetcher_fixture.fetch_profile.assert_called_once_with(mock_adapter_input)
        mock_section_assembler_fixture.assemble_sections.assert_called_once_with(USER_PROFILE_V3, mock_adapter_input)
        enrich_spy.assert_called_once_with(mock_adapter_input, mock_metadata, USER_PROFILE_V3)
        
        # 3. Verify the error path was not taken
        assert not isinstance(result, ClientErrorResponse)

        print(ClientSuccessResponse.model_dump_json(result, indent=2))
        print(result.display[0].model_dump_json(indent=2))
