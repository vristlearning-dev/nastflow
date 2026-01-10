"""
This test module should be tested with the mix response test are completed to ensure that all the pre-requisites are met.
"""
import pytest
from uuid import UUID
from datetime import datetime
from pydantic import ValidationError, BaseModel

from PyNast.services.resbuilder.builders.response_factory import InternalResponseFactory, ClientResponseFactory, FactoryBuildError
from PyNast.services.resbuilder.models.internal import InternalSuccessResponse, InternalErrorResponse, GenericPayload, ErrorDetails
from PyNast.services.resbuilder.models.client import ClientSuccessResponse, ClientErrorResponse, GenericClientError, ResponseMetadata, DisplaySection


@pytest.fixture
def internal_factory() -> InternalResponseFactory:
    """Provides an instance of the InternalResponseFactory."""
    return InternalResponseFactory()

@pytest.fixture
def client_factory() -> ClientResponseFactory:
    """Provides an instance of the ClientResponseFactory."""
    return ClientResponseFactory()

# --- Test Data ---

# Dummy DisplaySection for client success
class MockDisplaySection(DisplaySection):
     content : str

@pytest.fixture
def sample_payload() -> GenericPayload:
    """Provides a valid, simple payload for success tests."""
    return GenericPayload(data={"key": "value"})

@pytest.fixture
def sample_error_details() -> ErrorDetails:
    """
    Provides a valid ErrorDetails object.
    FIX: Added required 'error_type' field.
    """
    return ErrorDetails(
        code="INT_500", 
        message="Internal Server Error",
        error_type="TestInternalError" # This was missing
    )

@pytest.fixture
def sample_client_error() -> GenericClientError:
    """Provides a valid, simple client error object."""
    return GenericClientError(correlation_id="corr_test", message="Client Error", code="C400")

@pytest.fixture
def sample_display_list() -> list[MockDisplaySection]:
    """Provides a mock display list for client success tests."""
    return [MockDisplaySection(content="Test Content")]

@pytest.fixture
def sample_internal_metadata() -> dict:
    """
    Provides a valid metadata dict for INTERNAL responses.
    FIX: Replaced the confusing 'sample_metadata_dict'.
    """
    return {"trace_id": "trace-abc-123"}

@pytest.fixture
def sample_action_name() -> str:
    """
    Provides a simple action_name string for client factory tests.
    FIX: Decoupled from the old metadata fixture.
    """
    return "test_action"

@pytest.fixture
def sample_response_metadata() -> ResponseMetadata:
    """
    Provides a valid ResponseMetadata object.
    FIX: Creates object directly with correct fields, using the
    model definition you provided.
    """
    return ResponseMetadata(
        pipeline_id="pipe_test_123",
        execution_time_ms=150,
        api_version="1.1"
    )


# --- Tests for InternalResponseFactory ---

class TestInternalResponseFactory:

    def test_internal_factory_create_success(self, internal_factory, sample_payload, sample_internal_metadata):
        """Test creating a success response with payload and metadata."""
        response = internal_factory.create_success(payload=sample_payload, metadata=sample_internal_metadata)

        assert isinstance(response, InternalSuccessResponse)
        assert response.is_success is True
        assert response.payload == sample_payload
        assert response.metadata == sample_internal_metadata
        assert isinstance(response.response_id, UUID)
        assert isinstance(response.timestamp, datetime)

    def test_internal_factory_create_success_no_metadata(self, internal_factory, sample_payload):
        """Test creating a success response with payload only."""
        response = internal_factory.create_success(payload=sample_payload) # No metadata

        assert isinstance(response, InternalSuccessResponse)
        assert response.is_success is True
        assert response.payload == sample_payload
        assert response.metadata == {} # Should default to empty dict

    def test_internal_factory_create_error(self, internal_factory, sample_error_details, sample_internal_metadata):
        """
        Test creating an error response with error details and metadata.
        FIX: This test is now valid because sample_error_details is fixed.
        """
        response = internal_factory.create_error(error_details=sample_error_details, metadata=sample_internal_metadata)

        assert isinstance(response, InternalErrorResponse)
        assert response.is_success is False
        assert response.error == sample_error_details
        assert response.metadata == sample_internal_metadata
        assert isinstance(response.response_id, UUID)

    def test_internal_factory_create_error_no_metadata(self, internal_factory, sample_error_details):
        """
        Test creating an error response with error details only.
        FIX: This test is now valid because sample_error_details is fixed.
        """
        response = internal_factory.create_error(error_details=sample_error_details) # No metadata

        assert isinstance(response, InternalErrorResponse)
        assert response.is_success is False
        assert response.error == sample_error_details
        assert response.metadata == {} # Should default to empty dict


# --- Tests for ClientResponseFactory ---

class TestClientResponseFactory:

    def test_client_factory_create_success(self, client_factory, sample_display_list, sample_response_metadata, sample_action_name):
        """
        Test creating a client success response.
        FIX: This test is now valid as sample_response_metadata is fixed.
        """
        message = "Operation Successful"

        response = client_factory.create_success(
            action_name=sample_action_name,
            message=message,
            metadata=sample_response_metadata,
            display=sample_display_list
        )

        assert isinstance(response, ClientSuccessResponse)
        assert response.is_success is True
        assert response.action_name == sample_action_name
        assert response.message == message
        assert response.metadata == sample_response_metadata
        assert response.display == sample_display_list

    def test_client_factory_create_success_default_display(self, client_factory, sample_response_metadata, sample_action_name):
        """
        Test creating a client success response with default empty display list.
        FIX: This test is now valid as sample_response_metadata is fixed.
        """
        message = "Empty Result"

        response = client_factory.create_success(
            action_name=sample_action_name,
            message=message,
            metadata=sample_response_metadata
            # Display omitted
        )

        assert isinstance(response, ClientSuccessResponse)
        assert response.is_success is True
        assert response.display == [] # Should default to empty list

    def test_client_factory_create_error(self, client_factory, sample_client_error, sample_response_metadata, sample_action_name):
        """
        Test creating a client error response.
        FIX: This test is now valid as sample_response_metadata is fixed.
        """
        response = client_factory.create_error(
            action_name=sample_action_name,
            metadata=sample_response_metadata,
            error=sample_client_error
        )

        assert isinstance(response, ClientErrorResponse)
        assert response.is_success is False
        assert response.action_name == sample_action_name
        assert response.metadata == sample_response_metadata
        assert response.error == sample_client_error

    def test_client_factory_handles_valid_metadata_dict(self, client_factory, sample_client_error, sample_action_name):
        """
        Test creating client error when metadata is passed as a valid dict.
        FIX: This test now passes a *valid* dict to test conversion logic.
        """
        valid_metadata_dict = {
            "pipeline_id": "dict-pipe-456", 
            "execution_time_ms": 200
        }

        response = client_factory.create_error(
            action_name=sample_action_name,
            metadata=valid_metadata_dict, # Pass valid dict
            error=sample_client_error
        )

        assert isinstance(response, ClientErrorResponse)
        assert isinstance(response.metadata, ResponseMetadata)
        # Check that the factory correctly created the model from the dict
        assert response.metadata.pipeline_id == "dict-pipe-456"
        assert response.metadata.execution_time_ms == 200
        assert response.metadata.api_version == "1.0" # Check default

    def test_client_factory_handles_invalid_metadata_dict(self, client_factory, sample_client_error, sample_action_name):
        """Test client factory uses default metadata if dict validation fails."""
        invalid_metadata_dict = {"execution_time_ms": "not an int"}

        with pytest.raises(FactoryBuildError) as exc_info:


            response = client_factory.create_error(
                action_name=sample_action_name,
                metadata=invalid_metadata_dict, # Pass invalid dict
                error=sample_client_error
            )

            assert isinstance(response, ClientErrorResponse)
            assert isinstance(response.metadata, ResponseMetadata)
            # Check that default values are used
            assert response.metadata.api_version == "1.0"
            assert response.metadata.execution_time_ms is None
            assert response.metadata.pipeline_id is None

        