import pytest
import logging
from unittest.mock import MagicMock, Mock, patch
from dataclasses import replace

# Assuming response_pipeline.py and dependent models/factories are importable
# Adjust import path as needed
from PyNast.actions.models import Action
from PyNast.services.resbuilder.builders.response_builder import (
    ResponseContext, ResponseContextBuilder,
    IInternalBuildStrategy, DefaultInternalBuildStrategy, ExistingInternalBuildStrategy,
    IClientBuildStrategy, AdapterClientBuildStrategy,
    ResponsePipeline,
    ResponsePipelineError, ContextValidationError, StrategyExecutionError,
    ResponseAdapter, DisplaySection, CommandContext, # Interfaces/Placeholders
    ErrorDetails, GenericPayload, InternalSuccessResponse, InternalErrorResponse, # Internal Models
    ClientSuccessResponse, ClientErrorResponse, GenericClientError, ResponseMetadata, ClientError # Client Models
)
from PyNast.services.resbuilder.builders.response_factory import InternalResponseFactory, ClientResponseFactory
from PyNast.services.resbuilder.models.mixres import MixResponse
from pydantic import ValidationError

logger = logging.getLogger(__name__)

# --- Fixtures ---

@pytest.fixture
def mock_internal_factory():
    """Provides a MagicMock for InternalResponseFactory."""
    return MagicMock(spec=InternalResponseFactory)

@pytest.fixture
def mock_client_factory():
    """Provides a MagicMock for ClientResponseFactory."""
    return MagicMock(spec=ClientResponseFactory)

@pytest.fixture
def mock_response_adapter():
    """Provides a MagicMock for ResponseAdapter."""
    return MagicMock(spec=ResponseAdapter)

@pytest.fixture
def sample_command_context():
    """Provides a sample CommandContext."""
    context = MagicMock(spec=CommandContext)
    return context

@pytest.fixture
def success_context(sample_command_context):
    """
    FIX: Provides a valid ResponseContext for a success case.
    'payload_data' is the raw data, not a pre-nested structure.
    """
    return ResponseContext(
        message="Success Message",
        status_is_success=True,
        metadata={"action_name": "test_success", "correlation_id": "corr_s"},
        payload_type="generic",
        payload_data={"result": "ok"}, # FIX: This is the raw data
        internal_error_details={},
        command_context=sample_command_context
    )

@pytest.fixture
def error_context(sample_command_context):
    """
    FIX: Provides a valid ResponseContext for an error case.
    'internal_error_details' now includes the required 'error_type'.
    """
    error_details_dict = {
        "code": "E400", 
        "message": "Bad Request", 
        "severity": "WARN",
        "error_type": "TestError" # FIX: Added required field
    }
    return ResponseContext(
        message="Error Message",
        status_is_success=False,
        metadata={"action_name": "test_error", "correlation_id": "corr_e"},
        payload_type=None,
        payload_data={},
        internal_error_details=error_details_dict,
        command_context=sample_command_context
    )

# --- Tests for ResponseContextBuilder ---

class TestResponseContextBuilder:

    def test_context_builder_success_path(self):
        """Test: Building a valid success context returns the correct object."""
        logger.info("Testing ResponseContextBuilder success path")
        builder = ResponseContextBuilder()
        context = builder.with_success_status() \
            .with_message("All Good") \
            .with_metadata(action_name="do_stuff", key="value") \
            .with_payload(payload_type="test_payload", payload_data={"data": 123}) \
            .build()

        assert isinstance(context, ResponseContext)
        assert context.status_is_success is True
        assert context.message == "All Good"
        assert context.metadata == {"action_name": "do_stuff", "key": "value"}
        assert context.payload_type == "test_payload"
        assert context.payload_data == {"data": 123}
        assert context.internal_error_details == {}

    def test_context_builder_error_path(self):
        """Test: Building a valid error context returns the correct object."""
        logger.info("Testing ResponseContextBuilder error path")
        # Note: The builder does not validate the schema, only that it's a dict.
        error_dict = {"code": "E1", "message": "Failure", "error_type": "Test"}
        builder = ResponseContextBuilder()
        context = builder.with_error_status(error_details=error_dict) \
            .with_message("Operation Failed") \
            .with_metadata(action_name="fail_stuff") \
            .build()

        assert isinstance(context, ResponseContext)
        assert context.status_is_success is False
        assert context.message == "Operation Failed"
        assert context.metadata == {"action_name": "fail_stuff"}
        assert context.payload_type is None
        assert context.payload_data == {}
        assert context.internal_error_details == error_dict

    def test_context_builder_success_no_payload_defaults_generic(self):
        """
        Test: Success context without payload defaults payload_type to 'generic'.
        FIX: Assert that payload_data defaults to an empty dict.
        """
        logger.info("Testing ResponseContextBuilder default payload")
        builder = ResponseContextBuilder()
        context = builder.with_success_status() \
            .with_message("Default Payload") \
            .build() # No .with_payload() call

        # generic default payload = {'data':{}}
        print(context.payload_data)
        assert context.status_is_success is True
        assert context.payload_type == "generic"
        
        assert context.payload_data == {"data": {}} # FIX: Default is an empty dict

    def test_context_builder_requires_status(self):
        """Test: builder.build() raises ContextValidationError if status is not set."""
        logger.info("Testing builder requires status")
        builder = ResponseContextBuilder()
        builder.with_message("Status Missing")
        with pytest.raises(ContextValidationError, match="Response status must be set"):
            builder.build()

    def test_context_builder_requires_message(self):
        """Test: builder.build() raises ContextValidationError if message is not set."""
        logger.info("Testing builder requires message")
        builder = ResponseContextBuilder()
        builder.with_success_status()
        with pytest.raises(ContextValidationError, match="Response message must be set"):
            builder.build()

    def test_context_builder_invalid_message_type(self):
        """Test: with_message() raises TypeError for non-string message."""
        logger.info("Testing builder message type validation")
        builder = ResponseContextBuilder()
        with pytest.raises(TypeError):
            builder.with_message(123) # type: ignore

    def test_context_builder_empty_message(self):
        """Test: with_message() raises ValueError for empty message."""
        logger.info("Testing builder message empty validation")
        builder = ResponseContextBuilder()
        with pytest.raises(ValueError):
            builder.with_message("   ")

    def test_context_builder_invalid_error_details_type(self):
        """Test: with_error_status() raises TypeError for non-dict error_details."""
        logger.info("Testing builder error_details type validation")
        builder = ResponseContextBuilder()
        with pytest.raises(TypeError):
            builder.with_error_status(error_details="not a dict") # type: ignore

    def test_context_builder_invalid_payload_type(self):
        """Test: with_payload() raises TypeError for non-string payload_type."""
        logger.info("Testing builder payload_type type validation")
        builder = ResponseContextBuilder()
        with pytest.raises(TypeError):
            builder.with_payload(payload_type=123, payload_data={}) # type: ignore

    def test_context_builder_invalid_payload_data_type(self):
        """Test: with_payload() raises TypeError for non-dict payload_data."""
        logger.info("Testing builder payload_data type validation")
        builder = ResponseContextBuilder()
        with pytest.raises(TypeError):
            builder.with_payload(payload_type="test", payload_data="not a dict") # type: ignore

    def test_context_builder_status_override(self):
        """Test: Setting error status correctly clears payload fields."""
        logger.info("Testing builder status override logic")
        error_dict = {"code": "E1", "message": "Failure", "error_type": "Test"}
        builder = ResponseContextBuilder()
        context = builder.with_success_status() \
            .with_payload(payload_type="temp", payload_data={"a":1}) \
            .with_error_status(error_details=error_dict) \
            .with_message("Actually Failed") \
            .build()

        assert context.status_is_success is False
        assert context.internal_error_details == error_dict
        assert context.payload_type is None # Should be cleared
        assert context.payload_data == {} # Should be cleared
        assert context.message == "Actually Failed"

# --- Tests for DefaultInternalBuildStrategy ---

class TestDefaultInternalBuildStrategy:

    @pytest.fixture
    def default_internal_strategy(self, mock_internal_factory):
        """Provides DefaultInternalBuildStrategy instance with mock factory."""
        # This strategy maps "generic" to GenericPayload
        # and assumes smart mapping (e.g., GenericPayload(data=...))
        return DefaultInternalBuildStrategy(factory=mock_internal_factory)

    def test_default_internal_build_success(self, default_internal_strategy, success_context, mock_internal_factory):
        """
        Test: Strategy successfully builds an InternalSuccessResponse.
        FIX: Validates correct payload data passing with fixed fixture.
        """
        logger.info("Testing DefaultInternalBuildStrategy success path")

        print("success context: ", success_context)
        print("default_internal_strategy: ", default_internal_strategy)
        print("mock_internal_factory: ", mock_internal_factory)
        
        mock_success_response = Mock(spec=InternalSuccessResponse)
        mock_internal_factory.create_success.return_value = mock_success_response

        response = default_internal_strategy.build(success_context)
        print("response: ", response)

        # Check factory call arguments
        mock_internal_factory.create_success.assert_called_once()
        _, call_kwargs = mock_internal_factory.create_success.call_args
        
        # Check that the strategy correctly constructed the payload model
        assert "payload" in call_kwargs
        payload_arg = call_kwargs["payload"]
        assert isinstance(payload_arg, GenericPayload)
        # FIX: Check that the raw data was passed to the 'data' field
        assert payload_arg.data == success_context.payload_data
        
        assert call_kwargs["metadata"] == success_context.metadata
        assert response == mock_success_response

    def test_default_internal_build_error(self, default_internal_strategy, error_context, mock_internal_factory):
        """
        Test: Strategy successfully builds an InternalErrorResponse.
        FIX: This test is now valid as error_context is fixed.
        """
        logger.info("Testing DefaultInternalBuildStrategy error path")
        mock_error_response = Mock(spec=InternalErrorResponse)
        mock_internal_factory.create_error.return_value = mock_error_response

        response = default_internal_strategy.build(error_context)

        # Check factory call arguments
        mock_internal_factory.create_error.assert_called_once()
        _, call_kwargs = mock_internal_factory.create_error.call_args

        logging.info(f"Error Response: {response}")
        # Check that the strategy correctly constructed the ErrorDetails model
        assert "error_details" in call_kwargs
        error_arg = call_kwargs["error_details"]
        assert isinstance(error_arg, ErrorDetails)
        logger.info(f"Error Details: {error_arg}")
        assert error_arg.code == error_context.internal_error_details["code"]
        assert error_arg.message == error_context.internal_error_details["message"]
        assert error_arg.error_type == error_context.internal_error_details["error_type"]
        
        assert call_kwargs["metadata"] == error_context.metadata
        assert response == mock_error_response

    def test_default_internal_build_payload_validation_error(self,
        default_internal_strategy, success_context
    ):
        """
        Test: Strategy raises StrategyExecutionError if Pydantic validation fails.
        FIX: This test now passes *actual* invalid data instead of using patch.
        """
        logger.info("Testing DefaultInternalBuildStrategy payload validation failure")

        print("Default Internal Strategy: ", default_internal_strategy)
        
        
        # 1. Create an invalid context
        # GenericPayload's 'data' field expects a dict. We will pass a string.
        invalid_payload_context = replace(
            success_context,
            payload_data="this is not a dict" # This will cause a real ValidationError
        )

        # 2. Assert that the strategy catches the real ValidationError
        #    and re-raises it as a StrategyExecutionError.
        with pytest.raises(StrategyExecutionError, match="Invalid data provided.*generic"):
            default_internal_strategy.build(invalid_payload_context)



    def test_default_internal_build_error_details_validation_error(
        self, default_internal_strategy, error_context, mock_internal_factory
    ):
        """
        Test: Strategy uses a failsafe error if ErrorDetails validation fails.
        FIX: This test now passes *actual* invalid data (missing 'error_type')
        instead of using patch.
        """
        logger.info("Testing DefaultInternalBuildStrategy ErrorDetails validation failsafe")
        
        # 1. Create an invalid context
        # This dict is missing the required 'error_type' field.
        invalid_error_details_dict = {
            "code": "E400", 
            "message": "This error dict is missing 'error_type'"
        }
        
        # Use replace() to create a new context with the invalid data
        invalid_context = replace(
            error_context,
            internal_error_details=invalid_error_details_dict
        )

        # 2. Setup: Mock the factory's return value
        failsafe_mock = Mock(spec=InternalErrorResponse)
        mock_internal_factory.create_error.return_value = failsafe_mock

        # 3. Execute: This call should SUCCEED and not raise an exception
        # because the strategy's failsafe logic should catch the error.
        response = default_internal_strategy.build(invalid_context)

        # 4. Assert: Check that the factory was called with the *failsafe* error
        mock_internal_factory.create_error.assert_called_once()
        _, call_kwargs = mock_internal_factory.create_error.call_args
        
        # Check the error object that was ACTUALLY passed to the factory
        failsafe_error_arg = call_kwargs["error_details"]
        
        assert isinstance(failsafe_error_arg, ErrorDetails)
        
        # This is the key check: verify it's the failsafe error,
        # not the invalid one we provided.
        assert failsafe_error_arg.code == "INTERNAL_ERROR_BUILD_FAILURE"
        assert "server failed to construct the original error" in failsafe_error_arg.message.lower()
        
        # Check that the final response is the one from the factory
        assert response == failsafe_mock

# --- Tests for ExistingInternalBuildStrategy ---

class TestExistingInternalBuildStrategy:

    def test_existing_internal_build_returns_object(self, success_context):
        """Test: Strategy returns the exact response object it was constructed with."""
        logger.info("Testing ExistingInternalBuildStrategy returns its held object")
        mock_internal_response = Mock(spec=InternalSuccessResponse)
        strategy = ExistingInternalBuildStrategy(existing_response=mock_internal_response)

        response = strategy.build(success_context) # Context should be ignored
        assert response is mock_internal_response

    def test_existing_internal_build_invalid_type(self):
        """Test: Strategy constructor raises TypeError if given a non-response object."""
        logger.info("Testing ExistingInternalBuildStrategy type validation")
        with pytest.raises(TypeError, match="must be an instance of InternalSuccessResponse or InternalErrorResponse"):
            ExistingInternalBuildStrategy(existing_response={"not": "a response"}) # type: ignore


# --- Tests for AdapterClientBuildStrategy ---
# WARNING: This test is pending for Now until `ResponseAdapter package` is not
# integrated with response system completely and cleaned up.
class TestAdapterClientBuildStrategy:

    @pytest.fixture
    def adapter_client_strategy(self, mock_response_adapter, mock_client_factory):
        """Provides AdapterClientBuildStrategy instance with mocks."""
        return AdapterClientBuildStrategy(adapter=mock_response_adapter, client_factory=mock_client_factory)

    @pytest.fixture
    def mock_display_list(self):
        """Provides a mock display list for adapter returns."""
        class _MockSection(DisplaySection):
            def __init__(self, t: str): super().__init__(section_type=t)
        return [_MockSection("mock")]

    @pytest.fixture
    def mock_client_error(self):
        """Provides a mock client error for adapter returns."""
        return GenericClientError(correlation_id="c1", message="Client Err", code="C1")

    def test_adapter_client_build_success(
        self, adapter_client_strategy, success_context, mock_response_adapter, mock_client_factory, mock_display_list
    ):
        """
        Test: Strategy success path (InternalSuccess -> Adapter -> ClientSuccess).
        FIX: This test is now valid as success_context is fixed.
        """
        logger.info("Testing AdapterClientBuildStrategy success path")
        # --- Arrange ---
        # FIX: Construct payload correctly from fixed context
        internal_payload = GenericPayload(data=success_context.payload_data)
        internal_success = InternalSuccessResponse(payload=internal_payload, metadata=success_context.metadata)

        mock_response_adapter.translate_payload_to_display.return_value = mock_display_list
        mock_client_success_response = Mock(spec=ClientSuccessResponse)
        mock_client_factory.create_success.return_value = mock_client_success_response

        # --- Act ---
        response = adapter_client_strategy.build(success_context, internal_success)

        # --- Assert ---
        mock_response_adapter.translate_payload_to_display.assert_called_once_with(internal_payload)
        mock_client_factory.create_success.assert_called_once()
        _, call_kwargs = mock_client_factory.create_success.call_args
        assert call_kwargs["action_name"] == success_context.metadata["action_name"]
        assert call_kwargs["message"] == success_context.message
        assert isinstance(call_kwargs["metadata"], ResponseMetadata)
        assert call_kwargs["display"] == mock_display_list
        assert response == mock_client_success_response

    def test_adapter_client_build_error(
        self, adapter_client_strategy, error_context, mock_response_adapter, mock_client_factory, mock_client_error
    ):
        """
        Test: Strategy error path (InternalError -> Adapter -> ClientError).
        FIX: This test is now valid as error_context is fixed.
        """
        logger.info("Testing AdapterClientBuildStrategy error path")
        # --- Arrange ---
        # FIX: Construct error details correctly from fixed context
        internal_error_details = ErrorDetails(**error_context.internal_error_details)
        internal_error = InternalErrorResponse(error=internal_error_details, metadata=error_context.metadata)

        mock_response_adapter.translate_error_to_client_error.return_value = mock_client_error
        mock_client_error_response = Mock(spec=ClientErrorResponse)
        mock_client_factory.create_error.return_value = mock_client_error_response

        # --- Act ---
        response = adapter_client_strategy.build(error_context, internal_error)

        # --- Assert ---
        mock_response_adapter.translate_error_to_client_error.assert_called_once_with(internal_error_details)
        mock_client_factory.create_error.assert_called_once()
        _, call_kwargs = mock_client_factory.create_error.call_args
        assert call_kwargs["action_name"] == error_context.metadata["action_name"]
        assert isinstance(call_kwargs["metadata"], ResponseMetadata)
        assert call_kwargs["error"] == mock_client_error
        assert response == mock_client_error_response

    def test_adapter_client_build_adapter_payload_translation_fails(
         self, adapter_client_strategy, success_context, mock_response_adapter, mock_client_factory, mock_client_error
    ):
        """Test: Strategy failsafe (Adapter payload translation fails -> ClientError)."""
        logger.info("Testing AdapterClientBuildStrategy payload translation failsafe")
        # --- Arrange ---
        internal_payload = GenericPayload(data=success_context.payload_data)
        internal_success = InternalSuccessResponse(payload=internal_payload, metadata=success_context.metadata)
        translation_exception = ValueError("Adapter Failed Payload")

        mock_response_adapter.translate_payload_to_display.side_effect = translation_exception
        mock_response_adapter.translate_exception.return_value = mock_client_error
        mock_client_error_response = Mock(spec=ClientErrorResponse)
        mock_client_factory.create_error.return_value = mock_client_error_response

        # --- Act ---
        response = adapter_client_strategy.build(success_context, internal_success)

        # --- Assert ---
        mock_response_adapter.translate_payload_to_display.assert_called_once_with(internal_payload)
        mock_response_adapter.translate_exception.assert_called_once_with(translation_exception, success_context)
        mock_client_factory.create_error.assert_called_once()
        assert response == mock_client_error_response

    def test_adapter_client_build_adapter_error_translation_fails(
         self, adapter_client_strategy, error_context, mock_response_adapter, mock_client_factory, mock_client_error
    ):
        """Test: Strategy failsafe (Adapter error translation fails -> ClientError)."""
        logger.info("Testing AdapterClientBuildStrategy error translation failsafe")
        # --- Arrange ---
        internal_error_details = ErrorDetails(**error_context.internal_error_details)
        internal_error = InternalErrorResponse(error=internal_error_details, metadata=error_context.metadata)
        translation_exception = TypeError("Adapter Failed Error")

        mock_response_adapter.translate_error_to_client_error.side_effect = translation_exception
        mock_response_adapter.translate_exception.return_value = mock_client_error
        mock_client_error_response = Mock(spec=ClientErrorResponse)
        mock_client_factory.create_error.return_value = mock_client_error_response

        # --- Act ---
        response = adapter_client_strategy.build(error_context, internal_error)

        # --- Assert ---
        mock_response_adapter.translate_error_to_client_error.assert_called_once_with(internal_error_details)
        mock_response_adapter.translate_exception.assert_called_once_with(translation_exception, error_context)
        mock_client_factory.create_error.assert_called_once()
        assert response == mock_client_error_response

    @patch('response_pipeline.GenericClientError')
    def test_adapter_client_build_adapter_exception_translation_also_fails(
         self, mock_generic_client_error, adapter_client_strategy, success_context, mock_response_adapter, mock_client_factory
    ):
        """Test: Strategy ultimate failsafe (Adapter translation and exception handling fails)."""
        logger.info("Testing AdapterClientBuildStrategy ultimate failsafe")
        # --- Arrange ---
        internal_payload = GenericPayload(data=success_context.payload_data)
        internal_success = InternalSuccessResponse(payload=internal_payload, metadata=success_context.metadata)
        translation_exception = ValueError("Adapter Failed Payload")
        fallback_exception = RuntimeError("Translate Exception Failed!")

        mock_response_adapter.translate_payload_to_display.side_effect = translation_exception
        mock_response_adapter.translate_exception.side_effect = fallback_exception
        mock_client_error_response = Mock(spec=ClientErrorResponse)
        mock_client_factory.create_error.return_value = mock_client_error_response
        
        # --- Act ---
        response = adapter_client_strategy.build(success_context, internal_success)

        # --- Assert ---
        mock_response_adapter.translate_payload_to_display.assert_called_once()
        mock_response_adapter.translate_exception.assert_called_once_with(translation_exception, success_context)
        mock_client_factory.create_error.assert_called_once()
        
        # Check that the ultimate failsafe error was constructed and passed
        mock_generic_client_error.assert_called_once()
        _, constructor_kwargs = mock_generic_client_error.call_args
        assert constructor_kwargs["code"] == "E-PIPELINE-TRANSLATION-CRITICAL"
        assert constructor_kwargs["correlation_id"] == success_context.metadata["correlation_id"]
        
        assert response == mock_client_error_response

# --- Tests for ResponsePipeline ---
# WARNING: This test is pending for Now until `ResponseAdapter package` is not
# integrated with response system completely and cleaned up.
class TestResponsePipeline:

    @pytest.fixture
    def mock_internal_strategy(self):
        """Provides a MagicMock for IInternalBuildStrategy."""
        return MagicMock(spec=IInternalBuildStrategy)

    @pytest.fixture
    def mock_client_strategy(self):
        """Provides a MagicMock for IClientBuildStrategy."""
        return MagicMock(spec=IClientBuildStrategy)

    @pytest.fixture
    def pipeline(self, mock_internal_strategy, mock_client_strategy):
        """Provides a ResponsePipeline instance with mock strategies."""
        return ResponsePipeline(internal_strategy=mock_internal_strategy, client_strategy=mock_client_strategy)

    def test_pipeline_execution_success_path(
        self, pipeline, success_context, mock_internal_strategy, mock_client_strategy
    ):
        """Test: Pipeline orchestrates a full successful execution."""
        logger.info("Testing ResponsePipeline success path")
        # --- Arrange ---
        mock_internal_response = Mock(spec=InternalSuccessResponse)
        mock_internal_strategy.build.return_value = mock_internal_response
        mock_client_response = Mock(spec=ClientSuccessResponse)
        mock_client_strategy.build.return_value = mock_client_response

        # --- Act ---
        with patch('response_pipeline.MixResponse', return_value=Mock(spec=MixResponse)) as mock_mix_response_class:
            final_response = pipeline.execute(success_context)

        # --- Assert ---
        mock_internal_strategy.build.assert_called_once_with(success_context)
        mock_client_strategy.build.assert_called_once_with(success_context, mock_internal_response)
        mock_mix_response_class.assert_called_once_with(
            internal_response=mock_internal_response,
            client_response=mock_client_response
        )
        assert final_response == mock_mix_response_class.return_value

    def test_pipeline_execution_error_path(
        self, pipeline, error_context, mock_internal_strategy, mock_client_strategy
    ):
        """Test: Pipeline orchestrates a full error execution."""
        logger.info("Testing ResponsePipeline error path")
        # --- Arrange ---
        mock_internal_response = Mock(spec=InternalErrorResponse)
        mock_internal_strategy.build.return_value = mock_internal_response
        mock_client_response = Mock(spec=ClientErrorResponse)
        mock_client_strategy.build.return_value = mock_client_response

        # --- Act ---
        with patch('response_pipeline.MixResponse', return_value=Mock(spec=MixResponse)) as mock_mix_response_class:
            final_response = pipeline.execute(error_context)

        # --- Assert ---
        mock_internal_strategy.build.assert_called_once_with(error_context)
        mock_client_strategy.build.assert_called_once_with(error_context, mock_internal_response)
        mock_mix_response_class.assert_called_once_with(
            internal_response=mock_internal_response,
            client_response=mock_client_response
        )
        assert final_response == mock_mix_response_class.return_value

    def test_pipeline_invalid_context_type(self, pipeline):
        """Test: Pipeline execute() raises TypeError if context is not ResponseContext."""
        logger.info("Testing ResponsePipeline invalid context type")
        with pytest.raises(TypeError, match="requires a valid ResponseContext"):
            pipeline.execute(context="not a context") # type: ignore

    def test_pipeline_internal_strategy_fails(
        self, pipeline, success_context, mock_internal_strategy
    ):
        """Test: Pipeline correctly propagates exception from internal strategy."""
        logger.info("Testing ResponsePipeline internal strategy failure")
        strategy_exception = StrategyExecutionError("Internal Build Failed")
        mock_internal_strategy.build.side_effect = strategy_exception

        with pytest.raises(StrategyExecutionError, match="Internal Build Failed"):
            pipeline.execute(success_context)

    def test_pipeline_client_strategy_fails(
        self, pipeline, success_context, mock_internal_strategy, mock_client_strategy
    ):
        """Test: Pipeline correctly propagates exception from client strategy."""
        logger.info("Testing ResponsePipeline client strategy failure")
        mock_internal_response = Mock(spec=InternalSuccessResponse)
        mock_internal_strategy.build.return_value = mock_internal_response
        strategy_exception = StrategyExecutionError("Client Build Failed")
        mock_client_strategy.build.side_effect = strategy_exception

        with pytest.raises(StrategyExecutionError, match="Client Build Failed"):
            pipeline.execute(success_context)

    def test_pipeline_mix_response_validation_fails(
        self, pipeline, success_context, mock_internal_strategy, mock_client_strategy
    ):
        """Test: Pipeline propagates MixResponseValidationError if final build fails."""
        logger.info("Testing ResponsePipeline MixResponse validation failure")
        mock_internal_response = Mock(spec=InternalSuccessResponse)
        mock_internal_strategy.build.return_value = mock_internal_response
        mock_client_response = Mock(spec=ClientSuccessResponse)
        mock_client_strategy.build.return_value = mock_client_response

        validation_exception = MixResponseValidationError("Final Mix Failed Validation")
        with patch('response_pipeline.MixResponse', side_effect=validation_exception) as mock_mix_response_class:
            with pytest.raises(MixResponseValidationError, match="Final Mix Failed Validation"):
                pipeline.execute(success_context)

        mock_mix_response_class.assert_called_once_with(
             internal_response=mock_internal_response,
             client_response=mock_client_response
        )

    def test_pipeline_unexpected_exception(
         self, pipeline, success_context, mock_internal_strategy
    ):
         """Test: Pipeline wraps unexpected exceptions in ResponsePipelineError."""
         logger.info("Testing ResponsePipeline unexpected exception wrapping")
         unexpected_exception = RuntimeError("Something unexpected broke")
         mock_internal_strategy.build.side_effect = unexpected_exception

         with pytest.raises(ResponsePipelineError, match="Unexpected pipeline execution failure.*Something unexpected broke") as exc_info:
              pipeline.execute(success_context)

         assert exc_info.value.__cause__ is unexpected_exception