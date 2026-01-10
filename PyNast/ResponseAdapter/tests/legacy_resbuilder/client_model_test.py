import pytest
from pydantic import ValidationError, TypeAdapter

# Assuming client_response_refactored.py is importable
# Adjust import path as needed

from PyNast.services.resbuilder.models.client import (
    ClientResponseUnion, ClientSuccessResponse, ClientErrorResponse,
    ClientError, GenericClientError, DataOperationError, ResponseMetadata,
    DisplaySection # Use the placeholder/actual import
)

# --- Test ResponseMetadata ---

class TestResponseMetadata:
    """Test suite for the ResponseMetadata model."""

    def test_response_metadata_defaults(self):
        """Test creation with defaults."""
        meta = ResponseMetadata()
        
        # Check that optional fields default to None
        assert meta.pipeline_id is None
        assert meta.execution_time_ms is None
        # Check that 'api_version' has the correct default value
        assert meta.api_version == "1.0"

    def test_response_metadata_creation(self):
        """Test creation with specific values."""
        meta = ResponseMetadata(
            pipeline_id="pipe_123",
            execution_time_ms=150,
            api_version="2.1"
        )
        
        # Check that all fields are set correctly
        assert meta.pipeline_id == "pipe_123"
        assert meta.execution_time_ms == 150
        assert meta.api_version == "2.1"

# --- Test ClientError Models ---

class TestClientErrorModels:
    """Test suite for the ClientError discriminated union."""

    def test_generic_client_error_creation(self):
        """Test creating a GenericClientError."""
        error = GenericClientError(
            correlation_id="corr_abc",
            message="Something went wrong.",
            code="E500",
            severity="ERROR"
        )
        
        # Check the discriminator field
        assert error.error_kind == "generic"
        # Check all other fields
        assert error.correlation_id == "corr_abc"
        assert error.message == "Something went wrong."
        assert error.code == "E500"
        assert error.severity == "ERROR"

    def test_data_operation_error_creation(self):
        """Test creating a DataOperationError."""
        error = DataOperationError(
            correlation_id="corr_xyz",
            message="Invalid value in column.",
            code="D400",
            severity="WARN",
            operation="filter",
            column_name="age",
            row_number=42
        )
        
        # Check the discriminator field
        assert error.error_kind == "data_operation"
        # Check common error fields
        assert error.correlation_id == "corr_xyz"
        assert error.message == "Invalid value in column."
        assert error.code == "D400"
        assert error.severity == "WARN"
        # Check model-specific fields
        assert error.operation == "filter"
        assert error.column_name == "age"
        assert error.row_number == 42

    def test_client_error_missing_required(self):
        """Test validation fails if required fields are missing."""
        
        # Test missing correlation_id
        with pytest.raises(ValidationError) as exc_info_1:
            GenericClientError(message="Msg", code="C")
        assert "correlation_id" in str(exc_info_1.value)

        # Test missing message
        with pytest.raises(ValidationError) as exc_info_2:
            GenericClientError(correlation_id="corr", code="C")
        assert "message" in str(exc_info_2.value)

        # Test missing code
        with pytest.raises(ValidationError) as exc_info_3:
            GenericClientError(correlation_id="corr", message="Msg")
        assert "code" in str(exc_info_3.value)

# --- Test Client Response Envelopes ---

# Dummy DisplaySection for testing
class MockDisplaySection(DisplaySection):
     def __init__(self, content: str):
         super().__init__()
         self.content = content

class TestClientResponseEnvelopes:
    """Test suite for the ClientSuccessResponse and ClientErrorResponse models.
    """

    def test_client_success_response_creation(self):
        """Test creating a valid ClientSuccessResponse."""
        meta = ResponseMetadata(api_version="1.1")
        display = [MockDisplaySection(content="Data")]
        
        response = ClientSuccessResponse(
            action_name="get_data",
            metadata=meta,
            message="Data retrieved successfully.",
            display=display
        )
        
        # Check the discriminator field
        assert response.is_success is True
        # Check all other fields
        assert response.action_name == "get_data"
        assert response.metadata.api_version == "1.1"
        assert response.message == "Data retrieved successfully."
        # Check the display list
        assert len(response.display) == 1
        assert isinstance(response.display[0], MockDisplaySection)

    def test_client_success_response_defaults(self):
        """Test default display list if not provided."""
        meta = ResponseMetadata()
        response = ClientSuccessResponse(
            action_name="init",
            metadata=meta,
            message="Initialized."
            # 'display' is omitted
        )
        
        # Check the discriminator field
        assert response.is_success is True
        # Check that 'display' correctly defaults to an empty list
        assert response.display == []

    def test_client_error_response_creation(self):
        """Test creating a valid ClientErrorResponse."""
        meta = ResponseMetadata()
        error = GenericClientError(correlation_id="c1", message="Err", code="E1")
        
        response = ClientErrorResponse(
            action_name="fail_op",
            metadata=meta,
            error=error
        )
        
        # Check the discriminator field
        assert response.is_success is False
        # Check all other fields
        assert response.action_name == "fail_op"
        assert response.metadata == meta
        # Check the nested error object
        assert isinstance(response.error, GenericClientError)
        assert response.error.code == "E1"

        
# --- Test Union Validation ---
# FIX: Create a TypeAdapter for the Union. 
# This is the correct way to validate against a type alias.

ClientResponseUnionValidator = TypeAdapter(ClientResponseUnion)


class TestClientResponseUnion:
    """
    Test suite for the ClientResponseUnion discriminated union.
    """

    def test_union_success_parse(self):
        """Test parsing a valid success response dict."""
        display_dict = [{"section_type": "mock", "content": "hello"}]
        meta_dict = {"api_version": "1.0"}
        response_dict = {
            "is_success": True,
            "action_name": "act",
            "metadata": meta_dict,
            "message": "OK",
            "display": display_dict
        }
        
        response = ClientResponseUnionValidator.validate_python(response_dict)
        
        assert isinstance(response, ClientSuccessResponse)
        assert response.message == "OK"
        assert response.action_name == "act"
        assert len(response.display) == 1


    def test_union_error_parse(self):
        """
        Test parsing a valid error response dict.
        """
        error_dict = {"error_kind": "generic", "correlation_id": "c1", "message": "fail", "code": "E1"}
        meta_dict = {"api_version": "1.0"}
        response_dict = {
            "is_success": False,
            "action_name": "act",
            "metadata": meta_dict,
            "error": error_dict
        }
        
        response = ClientResponseUnionValidator.validate_python(response_dict)
        
        assert isinstance(response, ClientErrorResponse)
        assert isinstance(response.error, GenericClientError)
        assert response.error.code == "E1"

    def test_union_invalid_discriminator(self):
        """
        Test failure when 'is_success' discriminator is missing/invalid.
        FIX: Updated to use exc_info.value.errors()
        """
        meta_dict = {"api_version": "1.0"}
        error_dict = {"error_kind": "generic", "correlation_id": "c1", "message": "fail", "code": "E1"}
        
        # Case 1: Missing 'is_success'
        response_dict_missing = {"action_name": "act", "metadata": meta_dict, "error": error_dict}
        with pytest.raises(ValidationError) as exc_info_missing:
            ClientResponseUnionValidator.validate_python(response_dict_missing)
        
        # Check the structured error list
        errors = exc_info_missing.value.errors()
        
        assert len(errors) == 1
        assert errors[0]['type'] == 'union_tag_not_found'
        # Check that the error is about the discriminator
        assert errors[0]["ctx"]["discriminator"] == "'is_success'"

        # Case 2: Invalid 'is_success' (e.g., None)
        response_dict_invalid = {"is_success": None, "action_name": "act", "metadata": meta_dict, "error": error_dict}
        with pytest.raises(ValidationError) as exc_info_invalid:
            ClientResponseUnionValidator.validate_python(response_dict_invalid)

        # Check the structured error list
        errors_invalid = exc_info_invalid.value.errors()
        print(errors_invalid)
        assert len(errors_invalid) == 1
        assert errors_invalid[0]['type'] == 'union_tag_invalid'
        # Check that the error is about the discriminator
        assert errors_invalid[0]['ctx']['discriminator'] =="'is_success'"
        assert errors_invalid[0]['ctx']['tag']== 'None'
        assert "expected tags: True, False" in errors_invalid[0]['msg']


    def test_union_mismatched_fields_success(self):
        """
        Test failure if is_success=True but 'error' is provided.
        FIX: Updated to use exc_info.value.errors()
        """
        meta_dict = {"api_version": "1.0"}
        error_dict = {"error_kind": "generic", "correlation_id": "c1", "message": "fail", "code": "E1"}
        response_dict = {
            "is_success": True,
            "action_name": "act",
            "metadata": meta_dict,
            "message": "OK",
            "display": [],
            "error": error_dict # Extra field
        }
        
        with pytest.raises(ValidationError) as exc_info:
             ClientResponseUnionValidator.validate_python(response_dict)
        
        # Check the structured error list
        errors = exc_info.value.errors()
        assert len(errors) == 1
        # Check that the error is about an "extra" field
        assert errors[0]['type'] == 'extra_forbidden'
        # Check that it identifies the correct extra field
        assert 'error' in errors[0]['loc']


    def test_union_mismatched_fields_error(self):
        """
        Test failure if is_success=False but 'display' or 'message' are provided.
        FIX: Updated to use exc_info.value.errors()
        """
        meta_dict = {"api_version": "1.0"}
        error_dict = {"error_kind": "generic", "correlation_id": "c1", "message": "fail", "code": "E1"}
        response_dict = {
            "is_success": False,
            "action_name": "act",
            "metadata": meta_dict,
            "message": "Should not be here", # Extra field
            "display": [], # Extra field
            "error": error_dict
        }
        
        with pytest.raises(ValidationError) as exc_info:
             ClientResponseUnionValidator.validate_python(response_dict)

        # Check the structured error list
        errors = exc_info.value.errors()
        # We expect two "extra_forbidden" errors
        assert len(errors) == 2
        
        # Check for the 'message' field error
        assert any(err['type'] == 'extra_forbidden' and 'message' in err['loc'] for err in errors)
        # Check for the 'display' field error
        assert any(err['type'] == 'extra_forbidden' and 'display' in err['loc'] for err in errors)