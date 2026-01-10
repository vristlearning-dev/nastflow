import pytest
from pydantic import ValidationError, TypeAdapter
from datetime import datetime
from uuid import UUID
import logging

from PyNast.services.resbuilder.models.internal import (
    InternalResponse, InternalSuccessResponse, InternalErrorResponse,
    ErrorDetails, GenericPayload, AgentPayload, PipelinePayload,
    InternalPayload # The Union type
)


logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

# --- Helper assertion function ---
def assert_with_log(condition: bool, msg: str):
    if condition:
        logger.info(f"{msg}: ok")
    else:
        logger.error(f"{msg}: not ok")
    assert condition, f"Assertion failed: {msg}"

print("file path: ", __file__)

# --- Test ErrorDetails ---
def test_error_details_creation_minimal():
    """Test creating ErrorDetails with only mandatory fields."""
    
    # FIX: Added required 'error_type' field.
    error = ErrorDetails(
        code="TEST_001", 
        message="Minimal error",
        error_type="TestError"
    )
    
    assert error.code == "TEST_001"
    assert error.message == "Minimal error"
    assert error.error_type == "TestError"
    
    # --- Check all defaults ---
    assert error.severity == "ERROR"
    # FIX: Default is an empty dict from default_factory, not None.
    assert error.details == {}
    assert error.action_name is None
    assert error.action_id is None
    assert error.status == "error"
    # Check that the default_factory for correlation_id ran
    assert isinstance(error.correlation_id, str)
    assert len(error.correlation_id) == 32 # Default factory is uuid4().hex

def test_error_details_creation_full():
    """Test creating ErrorDetails with all fields."""
    details_dict = {"field": "value"}
    
    # FIX: Added required 'error_type' field.
    # FIX: Removed 'metadata' field. It does not exist on ErrorDetails 
    # and is forbidden by 'extra=forbid'.
    error = ErrorDetails(
        code="TEST_002",
        message="Full error",
        error_type="FullTestError",
        details=details_dict,
        severity="WARN",
        action_name="test_action",
        action_id="act_123",
        correlation_id="corr_abc", # Test overriding the default
        status="error" # Test setting the default explicitly
    )
    
    assert error.code == "TEST_002"
    assert error.message == "Full error"
    assert error.error_type == "FullTestError"
    assert error.details == details_dict
    assert error.severity == "WARN"
    assert error.action_name == "test_action"
    assert error.action_id == "act_123"
    assert error.correlation_id == "corr_abc"
    assert error.status == "error"

def test_error_details_missing_required_fields():
    """Test that ValidationError is raised if code, message, or error_type are missing."""
    
    # Missing message
    with pytest.raises(ValidationError):
        ErrorDetails(code="TEST_003", error_type="TestError") 

    # Missing code
    with pytest.raises(ValidationError):
        ErrorDetails(message="Missing code", error_type="TestError") 

    # FIX: Added check for missing required 'error_type'
    with pytest.raises(ValidationError):
        ErrorDetails(code="TEST_003", message="Missing error_type")

#=====================================================================================#
# --- Test Payload Models ---
#=====================================================================================#


def test_generic_payload_creation_with_data():
    """Test creating a GenericPayload with explicit data."""
    data = {"key": "value", "num": 123}
    payload = GenericPayload(data=data)
    
    # Check that the discriminator is set correctly
    assert payload.payload_type == "generic"
    # Check that the provided data is stored
    assert payload.data == data

def test_generic_payload_creation_with_defaults():
    """
    Test creating a GenericPayload with no data.
    This replaces the INVALID test 'test_generic_payload_requires_data'.
    """
    # FIX: The 'data' field is not required, it has a default_factory.
    # This call should SUCCEED.
    payload = GenericPayload()
    
    # Check that the discriminator is set correctly
    assert payload.payload_type == "generic"
    # Check that the 'data' field correctly defaults to an empty dict
    assert payload.data == {}

def test_agent_payload_creation():
    """Test creating an AgentPayload with all required fields."""
    step = {"step_type": "info", "content": "Test"}
    payload = AgentPayload(prompt="Test prompt", generated_step=step)
    
    # Check that the discriminator is set correctly
    assert payload.payload_type == "agent"
    # Check that the prompt is set
    assert payload.prompt == "Test prompt"
    # Check that the generated_step is set
    assert payload.generated_step == step

def test_agent_payload_missing_required_fields():
    """Test validation error if 'prompt' is missing for AgentPayload."""
    # The 'prompt' field is required (defined with '...')
    with pytest.raises(ValidationError) as exc_info:
        AgentPayload(generated_step={}) # Missing 'prompt'
    
    # Check that the error is about the 'prompt' field
    assert "prompt" in str(exc_info.value)

def test_pipeline_payload_creation_full():
    """Test creating a PipelinePayload with all fields provided."""
    config = [{"op": "filter", "column": "name"}]
    notes = "Test notes for pipeline"
    payload = PipelinePayload(pipeline_config=config, internal_notes=notes)
    
    # Check that the discriminator is set correctly
    assert payload.payload_type == "pipeline"
    # Check that the config list is set
    assert payload.pipeline_config == config
    # Check that the optional notes are set
    assert payload.internal_notes == notes

def test_pipeline_payload_creation_defaults():
    """Test creating a PipelinePayload with default values."""
    # Both 'pipeline_config' and 'internal_notes' are optional.
    payload = PipelinePayload()
    
    # Check that the discriminator is set correctly
    assert payload.payload_type == "pipeline"
    # Check that 'pipeline_config' defaults to an empty list
    assert payload.pipeline_config == []
    # Check that 'internal_notes' defaults to None
    assert payload.internal_notes is None

#=====================================================================================#
# --- Test Response Envelopes (Success/Error) ---
#=====================================================================================#

class TestResponseEnvelopes:
    """
    Test suite for InternalSuccessResponse and InternalErrorResponse
    using assert_with_log for detailed pass/fail logging.
    """

    def test_internal_success_response_creation(self):
        logger.info("\nExecuting test_internal_success_response_creation: Test creating a valid success response with default metadata")

        payload = GenericPayload(data={"result": "ok"})
        response = InternalSuccessResponse(payload=payload)

        assert_with_log(response.is_success is True, "Discriminator field")
        assert_with_log(isinstance(response.payload, GenericPayload), "Payload instance")
        assert_with_log(response.payload.data == {"result": "ok"}, "Payload data integrity")
        assert_with_log(isinstance(response.response_id, UUID), "Response ID generated")
        assert_with_log(isinstance(response.timestamp, datetime), "Timestamp generated")
        assert_with_log(response.metadata == {}, "Metadata default")

    def test_internal_success_response_with_metadata(self):
        logger.info("\nExecuting test_internal_success_response_with_metadata: Test creating a success response with custom metadata")

        payload = GenericPayload(data={})
        meta = {"action": "run_test", "trace_id": "xyz-123"}
        response = InternalSuccessResponse(payload=payload, metadata=meta)

        assert_with_log(response.is_success is True, "Discriminator field")
        assert_with_log(response.metadata == meta, "Metadata correctly set")
        assert_with_log(response.payload.data == {}, "Payload integrity")

    def test_internal_error_response_creation(self):
        logger.info("\nExecuting test_internal_error_response_creation: Test creating a valid error response")

        error_model = ErrorDetails(
            code="E500",
            message="Server Error",
            error_type="InternalServerError"
        )
        response = InternalErrorResponse(error=error_model)

        assert_with_log(response.is_success is False, "Discriminator field")
        assert_with_log(isinstance(response.error, ErrorDetails), "Error instance")
        assert_with_log(response.error.code == "E500", "Error code integrity")
        assert_with_log(response.error.error_type == "InternalServerError", "Newly added required field")
        assert_with_log(isinstance(response.response_id, UUID), "Response ID generated")
        assert_with_log(isinstance(response.timestamp, datetime), "Timestamp generated")
        assert_with_log(response.metadata == {}, "Metadata default")

    def test_internal_error_response_with_metadata(self):
        logger.info("\nExecuting test_internal_error_response_with_metadata: Test creating an error response with custom metadata")

        error_model = ErrorDetails(
            code="E404",
            message="Not Found",
            error_type="ResourceNotFoundError"
        )
        meta = {"resource_id": "res_123"}
        response = InternalErrorResponse(error=error_model, metadata=meta)

        assert_with_log(response.is_success is False, "Discriminator field")
        assert_with_log(response.metadata == meta, "Metadata correctly set")
        assert_with_log(response.error.code == "E404", "Error code integrity")
        assert_with_log(response.error.error_type == "ResourceNotFoundError", "Newly added required field")

#=====================================================================================#
# --- Test Union Validation ---
#=====================================================================================#
# Pydantic's discriminated union handles this, but we can add illustrative tests.




# Create a TypeAdapter for our top-level Annotated Union.
# This is the correct Pydantic v2 way to validate data against it.
InternalResponseValidator = TypeAdapter(InternalResponse)


class TestInternalResponseUnion:
    """
    Test suite for the main InternalResponse discriminated union.
    FIX: All tests are updated to use TypeAdapter(InternalResponse) 
    to fix the AttributeError.
    """

    def test_internal_response_union_success(self):
        """Test that a valid success response dict correctly parses into the union."""
        payload_dict = {"payload_type": "generic", "data": {"status": "done"}}
        response_dict = {"is_success": True, "payload": payload_dict}
        
        # FIX: Use TypeAdapter(...).model_validate()
        response = InternalResponseValidator.validate_python(response_dict)
        
        # Check that it parsed into the correct model
        assert isinstance(response, InternalSuccessResponse)
        # Check payload data integrity
        assert response.payload.data == {"status": "done"}

    def test_internal_response_union_error(self):
        """
        Test that a valid error response dict correctly parses into the union.
        FIX: This test was INVALID. Added 'error_type' to the error dict.
        """
        # FIX: Added required 'error_type'
        error_dict = {
            "code": "AUTH_001", 
            "message": "Unauthorized",
            "error_type": "AuthError"
        }
        response_dict = {"is_success": False, "error": error_dict}
        
        # FIX: Use TypeAdapter(...).model_validate()
        response = InternalResponseValidator.validate_python(response_dict)
        
        # Check that it parsed into the correct model
        assert isinstance(response, InternalErrorResponse)
        # Check error data integrity
        assert response.error.code == "AUTH_001"
        assert response.error.error_type == "AuthError"


    def test_internal_response_union_invalid_discriminator(self):
        """Test failure when discriminator ('is_success') is missing or invalid."""
        payload_dict = {"payload_type": "generic", "data": {}}
        
        # Case 1: Missing 'is_success'
        response_dict_missing = {"payload": payload_dict}
        with pytest.raises(ValidationError) as exc_info_missing:
            # FIX: Use TypeAdapter
            InternalResponseValidator.validate_python(response_dict_missing)
        # Check that the error is about the discriminator
        assert "is_success" in str(exc_info_missing.value)

        # Case 2: Invalid 'is_success'
        response_dict_invalid = {"is_success": "maybe", "payload": payload_dict}
        with pytest.raises(ValidationError) as exc_info_invalid:
            # FIX: Use TypeAdapter
            InternalResponseValidator.validate_python(response_dict_invalid)
        # Check that the error is about the discriminator value
        assert "is_success" in str(exc_info_invalid.value)

    def test_internal_response_union_mismatched_fields_success(self):
        """Test failure if is_success=True but an 'error' field is provided."""
        payload_dict = {"payload_type": "generic", "data": {}}
        error_dict = {
            "code": "ERR", 
            "message": "Error", 
            "error_type": "TestError"
        }
        response_dict = {
            "is_success": True, 
            "payload": payload_dict, 
            "error": error_dict
        }
        
        with pytest.raises(ValidationError) as exc_info:
            # FIX: Use TypeAdapter
            InternalResponseValidator.validate_python(response_dict)
        
        # Check that the error is about an "extra" field
        errs = exc_info.value.errors()
        assert any(err["type"] == "extra_forbidden" for err in errs)
        assert any("error" in err["loc"] for err in errs)

    def test_internal_response_union_mismatched_fields_error(self):
        """
        Test failure if is_success=False but a 'payload' field is provided.
        FIX: This test was INVALID. Added 'error_type' to the error dict.
        """
        payload_dict = {"payload_type": "generic", "data": {}}
        # FIX: Added required 'error_type' to make the error_dict valid
        error_dict = {
            "code": "ERR", 
            "message": "Error", 
            "error_type": "TestError"
        }
        response_dict = {
            "is_success": False, 
            "payload": payload_dict, 
            "error": error_dict
        }

        with pytest.raises(ValidationError) as exc_info:
            # FIX: Use TypeAdapter
            InternalResponseValidator.validate_python(response_dict)
            
        # Check that the error is about an "extra" field
        errs = exc_info.value.errors()
        assert any(err["type"] == "extra_forbidden" for err in errs)
        assert any("payload" in err["loc"] for err in errs)
#=====================================================================================#
# --- Test Serialization ---
#=====================================================================================#
import json

class TestSerialization:
    """
    Test suite for the JSON serialization of the response envelopes.
    """

    def test_success_response_serialization(self):
        """
        Test JSON serialization of a valid InternalSuccessResponse.
        FIX: Refactored to deserialize JSON for robust testing.
        """
        
        # 1. Setup: Create a valid payload and response
        payload = AgentPayload(prompt="p", generated_step={"gs": 1})
        response = InternalSuccessResponse(payload=payload, metadata={"m": "v"})
        
        # 2. Execute: Dump the model to a JSON string
        json_str = response.model_dump_json()

        # 3. Deserialize: Convert the JSON string back to a Python dict
        data = json.loads(json_str)

        # 4. Assert: Check the dictionary structure and values
        # Check the discriminator
        assert data["is_success"] is True
        # Check that the 'error' key is completely absent
        assert "error" not in data
        
        # Check the nested payload
        assert "payload" in data
        assert data["payload"]["payload_type"] == "agent"
        assert data["payload"]["prompt"] == "p"
        
        # Check the metadata
        assert "metadata" in data
        assert data["metadata"]["m"] == "v"
        
        # Check auto-generated fields (we can't know the value, but we can check presence/type)
        assert "response_id" in data
        assert isinstance(data["response_id"], str)
        assert "timestamp" in data
        assert isinstance(data["timestamp"], str)

    def test_error_response_serialization(self):
        """
        Test JSON serialization of a valid InternalErrorResponse.
        FIX: Refactored to deserialize JSON for robust testing.
        """
        
        # 1. Setup
        error = ErrorDetails(
            code="E1", 
            message="Msg", 
            details={"d": 2}, 
            error_type="TestError"
        )
        response = InternalErrorResponse(error=error, metadata={"m": "v"})
        
        # 2. Execute
        json_str = response.model_dump_json()
        
        # 3. Deserialize
        data = json.loads(json_str)

        # 4. Assert
        # Check the discriminator
        assert data["is_success"] is False
        # Check that the 'payload' key is completely absent
        assert "payload" not in data
        
        # Check the nested error object
        assert "error" in data
        assert data["error"]["code"] == "E1"
        assert data["error"]["error_type"] == "TestError"
        assert data["error"]["details"] == {"d": 2}

        # Check the metadata
        assert "metadata" in data
        assert data["metadata"]["m"] == "v"