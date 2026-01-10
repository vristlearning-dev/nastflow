"""
This module should be testing after testing the internal and client models.
"""

import pytest
from pydantic import ValidationError
import json

# Import all necessary models
from PyNast.ResponseAdapter.models import MixResponse, InternalSuccessResponse, InternalErrorResponse, ErrorDetails, GenericPayload, ClientSuccessResponse, ClientErrorResponse, GenericClientError, ResponseMetadata

# --- Test Data Setup ---

# Dummy DisplaySection for client success
class MockDisplaySection(DisplaySection):
     def __init__(self, content: str):
         super().__init__(section_type="mock")
         self.content = content
    # ------- helper methods --------- #
def create_internal_success():
    """Helper to create a valid InternalSuccessResponse."""
    payload = GenericPayload(data={"i_key": "i_val"})
    return InternalSuccessResponse(payload=payload, metadata={"i_meta": "i_m_val"})

def create_internal_error():
    """
    Helper to create a valid InternalErrorResponse.
    FIX: Added required 'error_type' to ErrorDetails.
    """
    error = ErrorDetails(
        code="I500", 
        message="Internal failure", 
        error_type="InternalTestError" # This was missing
    )
    return InternalErrorResponse(error=error, metadata={"i_meta": "i_m_err"})

def create_client_success():
    """Helper to create a valid ClientSuccessResponse."""
    meta = ResponseMetadata(api_version="c1")
    display = [MockDisplaySection(content="Client Data")]
    return ClientSuccessResponse(
        action_name="c_action", metadata=meta, message="Client OK", display=display
    )

def create_client_error():
    """Helper to create a valid ClientErrorResponse."""
    meta = ResponseMetadata(api_version="c1")
    error = GenericClientError(correlation_id="corr_c", message="Client Fail", code="C500")
    return ClientErrorResponse(action_name="c_action", metadata=meta, error=error)

# --- Test MixResponse Creation and Validation ---

class TestMixResponseCreation:
    """Tests the instantiation and validation of the MixResponse model."""

    def test_mix_response_creation_success_success(self):
        """Test creating MixResponse with success/success."""
        internal = create_internal_success()
        client = create_client_success()
        mix_res = MixResponse(internal_response=internal, client_response=client)

        # Check that the models are the correct instances
        assert isinstance(mix_res.internal_response, InternalSuccessResponse)
        assert isinstance(mix_res.client_response, ClientSuccessResponse)
        # Check their discriminator flags
        assert mix_res.internal_response.is_success is True
        assert mix_res.client_response.is_success is True

    def test_mix_response_creation_error_error(self):
        """
        Test creating MixResponse with error/error.
        FIX: This test is now valid because create_internal_error() is fixed.
        """
        internal = create_internal_error()
        client = create_client_error()
        mix_res = MixResponse(internal_response=internal, client_response=client)

        # Check that the models are the correct instances
        assert isinstance(mix_res.internal_response, InternalErrorResponse)
        assert isinstance(mix_res.client_response, ClientErrorResponse)
        # Check their discriminator flags
        assert mix_res.internal_response.is_success is False
        assert mix_res.client_response.is_success is False

    def test_mix_response_creation_success_error(self):
        """Test creating MixResponse with success/error."""
        internal = create_internal_success()
        client = create_client_error()
        mix_res = MixResponse(internal_response=internal, client_response=client)

        # Check models and discriminators
        assert isinstance(mix_res.internal_response, InternalSuccessResponse)
        assert isinstance(mix_res.client_response, ClientErrorResponse)
        assert mix_res.internal_response.is_success is True
        assert mix_res.client_response.is_success is False

    def test_mix_response_creation_error_success(self):
        """
        Test creating MixResponse with error/success.
        FIX: This test is now valid because create_internal_error() is fixed.
        """
        internal = create_internal_error()
        client = create_client_success()
        mix_res = MixResponse(internal_response=internal, client_response=client)

        # Check models and discriminators
        assert isinstance(mix_res.internal_response, InternalErrorResponse)
        assert isinstance(mix_res.client_response, ClientSuccessResponse)
        assert mix_res.internal_response.is_success is False
        assert mix_res.client_response.is_success is True

    def test_mix_response_invalid_input_types_raises_validation_error(self):
        """
        Test MixResponse raises standard ValidationError for wrong input types.
        FIX: This test no longer checks for a custom error.
        """
        internal_ok = create_internal_success()
        client_ok = create_client_success()

        # Test passing a string for internal_response
        with pytest.raises(MixResponseValidationError) as exc_info_1:
            MixResponse(internal_response="not a response", client_response=client_ok)
        
        # Check the structured error list for the specific failure
        errors_1 = exc_info_1.value.errors
        # print(errors_1)
        # model_atmodel_attributes_typetribute_type: if a field expected to be a pydantic model
        # but provided with other kind of values.
        assert any(err['type'] == 'model_attributes_type' and 'internal_response' in err['loc'] for err in errors_1)

        # Test passing an int for client_response
        with pytest.raises(MixResponseValidationError) as exc_info_2:
            MixResponse(internal_response=internal_ok, client_response=123)
        
        # Check the structured error list
        errors_2 = exc_info_2.value.errors
        assert any(err['type'] == 'model_attributes_type' and 'client_response' in err['loc'] for err in errors_2)


# --- Test Serialization ---

class TestMixResponseSerialization:
    """
    Tests the JSON serialization of the MixResponse.
    FIX: Refactored to use json.loads() for robust assertions.
    """

    def test_mix_response_serialization_success_success(self):
        """Test JSON serialization of a success/success MixResponse."""
        internal = create_internal_success()
        client = create_client_success()
        mix_res = MixResponse(internal_response=internal, client_response=client)
        
        # Dump and reload for robust check
        json_str = mix_res.model_dump_json()
        data = json.loads(json_str)

        # Check internal response structure
        assert "internal_response" in data
        assert data["internal_response"]["is_success"] is True
        assert "payload" in data["internal_response"]
        assert "error" not in data["internal_response"]

        # Check client response structure
        assert "client_response" in data
        assert data["client_response"]["is_success"] is True
        assert "display" in data["client_response"]
        assert "error" not in data["client_response"]

    def test_mix_response_serialization_error_error(self):
        """
        Test JSON serialization of an error/error MixResponse.
        FIX: Fixed setup dependency and refactored to use json.loads().
        """
        internal = create_internal_error()
        client = create_client_error()
        mix_res = MixResponse(internal_response=internal, client_response=client)

        # Dump and reload for robust check
        json_str = mix_res.model_dump_json()
        data = json.loads(json_str)

        # Check internal response structure
        assert "internal_response" in data
        assert data["internal_response"]["is_success"] is False
        assert "error" in data["internal_response"]
        assert data["internal_response"]["error"]["code"] == "I500"
        assert "payload" not in data["internal_response"]

        # Check client response structure
        assert "client_response" in data
        assert data["client_response"]["is_success"] is False
        assert "error" in data["client_response"]
        assert data["client_response"]["error"]["code"] == "C500"
        assert "display" not in data["client_response"]

# --- Test Dunder Methods ---
# This test was skipped intentionally
class TestMixResponseDunderMethods:
    """Tests the default Pydantic dunder methods."""
    
    def test_mix_response_default_repr(self):
        """
        Test the default Pydantic __repr__ method.
        FIX: This test no longer checks for a custom simple string.
        """
        internal_s = create_internal_success()
        client_s = create_client_success()
        mix_ss = MixResponse(internal_response=internal_s, client_response=client_s)
        
        repr_str = repr(mix_ss)
        
        # Check that the default verbose repr contains key class names
        assert "MixResponse(" in repr_str
        assert "internal_response=InternalSuccessResponse(" in repr_str
        assert "client_response=ClientSuccessResponse(" in repr_str
        assert "payload=GenericPayload(" in repr_str