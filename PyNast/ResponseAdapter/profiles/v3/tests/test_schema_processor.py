from __future__ import annotations
import pytest
from typing import List, Dict, Any
from pydantic import BaseModel, Field, EmailStr, ValidationError

from ....exceptions import SectionBuilderError
from ..schema_processor import DefaultSchemaProcessor
from ..profile_models import SchemaConfig
from .... import registries as reg

# --- Mock Pydantic Models for Testing ---

class User(BaseModel):
    id: int
    name: str
    email: EmailStr

class UserProfile(BaseModel):
    user_info: User
    source: str

# --- Pytest Test Class ---

class TestDefaultSchemaProcessor:

    @pytest.fixture(autouse=True)
    def setup_registries(self):
        # Register mock schemas for the tests
        reg.SimpleSchemaRegistry.register("UserSchema", User)
        reg.SimpleSchemaRegistry.register("UserProfileSchema", UserProfile)
        yield
        # Teardown: clear the registry after tests
        reg.SimpleSchemaRegistry._registry = {}

    @pytest.fixture
    def processor(self) -> DefaultSchemaProcessor:
        return DefaultSchemaProcessor()

    @pytest.fixture
    def mock_context(self) -> Any:
        # Mock the adapter input context, not needed for this processor but required by the interface
        class MockAdapterInput:
            pass
        return MockAdapterInput()

    def test_process_single_object_root_mapping(self, processor, mock_context):
        """Tests processing a single dictionary that maps directly to the schema."""
        config = SchemaConfig(
            schema_name="UserSchema",
            expects="dict",
            data_mapping="__root__"
        )
        data = {"id": 1, "name": "John Doe", "email": "john.doe@example.com"}

        result = processor.process(data=data, config=config, context=mock_context)

        assert isinstance(result, User)
        assert result.id == 1
        assert result.name == "John Doe"

    def test_process_list_of_objects(self, processor, mock_context):
        """Tests processing a list of dictionaries when is_list is True."""
        config = SchemaConfig(
            schema_name="UserSchema",
            expects="list.dicts",
            is_list=True,
            data_mapping="__root__" # __root__ applies to each item in the list
        )
        data = [
            {"id": 1, "name": "John Doe", "email": "john.doe@example.com"},
            {"id": 2, "name": "Jane Doe", "email": "jane.doe@example.com"}
        ]

        result = processor.process(data=data, config=config, context=mock_context)

        assert isinstance(result, list)
        assert len(result) == 2
        assert isinstance(result[0], User)
        assert result[1].name == "Jane Doe"

    def test_process_with_dot_path_mapping(self, processor, mock_context):
        """Tests mapping nested data using dot-path notation."""
        config = SchemaConfig(
            schema_name="UserSchema",
            expects="dict",
            data_mapping={
                "user.id": "id",
                "user.details.name": "name",
                "contact.email": "email"
            }
        )
        data = {
            "user": {
                "id": 100,
                "details": {"name": "Alice"}
            },
            "contact": {"email": "alice@example.com"}
        }

        result = processor.process(data=data, config=config, context=mock_context)

        assert isinstance(result, User)
        assert result.id == 100
        assert result.name == "Alice"
        assert result.email == "alice@example.com"

    def test_process_with_static_fields(self, processor, mock_context):
        """Tests that static fields are correctly injected into the final model."""
        config = SchemaConfig(
            schema_name="UserProfileSchema",
            expects="dict",
            data_mapping={"user_data": "user_info"},
            static_fields={"source": "StaticTestSource"}
        )
        data = {"user_data": {"id": 1, "name": "Test", "email": "test@example.com"}}

        result = processor.process(data=data, config=config, context=mock_context)

        assert isinstance(result, UserProfile)
        assert result.source == "StaticTestSource"
        assert isinstance(result.user_info, User)
        assert result.user_info.name == "Test"

    def test_process_fails_on_invalid_data(self, processor, mock_context):
        """Tests that a Pydantic validation error is correctly wrapped."""
        config = SchemaConfig(
            schema_name="UserSchema",
            expects="dict",
            data_mapping="__root__"
        )
        # Data with an invalid email
        data = {"id": 1, "name": "John Doe", "email": "not-an-email"}

        with pytest.raises(SectionBuilderError) as exc_info:
            processor.process(data=data, config=config, context=mock_context)
        
        assert "Data failed validation against domain schema 'UserSchema'" in str(exc_info.value)
        assert isinstance(exc_info.value.__cause__, ValidationError)

    def test_process_fails_on_missing_path(self, processor, mock_context):
        """Tests that a GlomError for a missing path is correctly wrapped."""
        config = SchemaConfig(
            schema_name="UserSchema",
            expects="dict",
            data_mapping={"user.non_existent_path": "name"}
        )
        data = {"user": {"id": 1}}

        with pytest.raises(SectionBuilderError) as exc_info:
            processor.process(data=data, config=config, context=mock_context)

        assert "Could not resolve source path 'user.non_existent_path'" in str(exc_info.value)

    def test_process_list_of_nested_objects_with_mapping(self, processor, mock_context):
        """Tests the complex case of processing a list of nested objects with dot-path mapping."""
        config = SchemaConfig(
            schema_name="UserSchema",
            expects="list.dicts",
            is_list=True,
            data_mapping={
                "identity.id": "id",
                "identity.personal.name": "name",
                "contact_info.email_address": "email"
            }
        )
        data = [
            {
                "identity": {"id": 1, "personal": {"name": "Alice"}},
                "contact_info": {"email_address": "alice@example.com"}
            },
            {
                "identity": {"id": 2, "personal": {"name": "Bob"}},
                "contact_info": {"email_address": "bob@example.com"}
            }
        ]

        result = processor.process(data=data, config=config, context=mock_context)

        assert isinstance(result, list)
        assert len(result) == 2
        assert isinstance(result[0], User)
        assert result[0].id == 1
        assert result[0].name == "Alice"
        assert result[1].id == 2
        assert result[1].name == "Bob"


# --- Future-Facing Tests for Advanced Scenarios ---
# The following test classes document the limitations of the current V3 processor
# and serve as a blueprint for future enhancements (V4 and beyond).

@pytest.mark.xfail(reason="V3 does not support conditional logic in static_fields. This requires a V4 feature.")
class TestScenarioConditionalStaticFields:
    def test_conditional_static_field_injection(self, processor, mock_context):
        """Tests injecting a static field whose value depends on the source data."""
        class Alert(BaseModel):
            source_system: str
            priority: str

        reg.SimpleSchemaRegistry.register("AlertSchema", Alert)
        config = SchemaConfig(
            schema_name="AlertSchema",
            expects="dict",
            data_mapping={"source": "source_system"},
            # This is hypothetical syntax for a future version
            static_fields={"priority": "High if data.source == 'SystemA' else 'Medium'"}
        )
        data = {"source": "SystemA"}

        result = processor.process(data=data, config=config, context=mock_context)

        assert isinstance(result, Alert)
        assert result.priority == "High" # This will fail; the processor will literally assign the string expression.


@pytest.mark.xfail(reason="V3 does not support computations in data_mapping. This requires a V4 feature.")
class TestScenarioComputedValues:
    def test_computed_value_from_config(self, processor, mock_context):
        """Tests creating a computed field directly from the configuration."""
        class Trade(BaseModel):
            id: str
            total_value: float

        reg.SimpleSchemaRegistry.register("TradeSchema", Trade)
        config = SchemaConfig(
            schema_name="TradeSchema",
            expects="dict",
            # This is hypothetical syntax for a future version
            data_mapping={
                "trade_id": "id",
                "total_value": "data.quantity * data.price"
            }
        )
        data = {"trade_id": "T123", "quantity": 100, "price": 15.5}

        result = processor.process(data=data, config=config, context=mock_context)

        assert isinstance(result, Trade)
        assert result.total_value == 1550.0 # This will fail; glom does not execute expressions this way.


@pytest.mark.xfail(reason="V3 does not support dynamic schema selection from a discriminator field.")
class TestScenarioDynamicSchemaSelection:
    def test_heterogeneous_list_processing(self, processor, mock_context):
        """Tests processing a list containing different types of objects."""
        class LoginEvent(BaseModel):
            user: str
        class AlertEvent(BaseModel):
            message: str
        
        reg.SimpleSchemaRegistry.register("LoginEventSchema", LoginEvent)
        reg.SimpleSchemaRegistry.register("AlertEventSchema", AlertEvent)

        config = SchemaConfig(
            schema_name="LoginEventSchema", # A single schema is required, which is the limitation
            is_list=True,
            expects="list.dicts",
            # Hypothetical V4 config
            # schema_discriminator_field="type",
            # schema_mapping={"login": "LoginEventSchema", "alert": "AlertEventSchema"}
            data_mapping="__root__"
        )
        data = [
            {"type": "login", "user": "alice"},
            {"type": "alert", "message": "System critical"}
        ]

        result = processor.process(data=data, config=config, context=mock_context)

        # This will fail because the second item is not a valid LoginEvent
        assert isinstance(result[0], LoginEvent)
        assert isinstance(result[1], AlertEvent)


@pytest.mark.xfail(reason="V3 SchemaProcessor is a pure function and cannot perform I/O for data enrichment.")
class TestScenarioDataEnrichment:
    def test_data_enrichment_via_lookup(self, processor, mock_context):
        """Tests enriching a model by looking up a value from an external source."""
        class Order(BaseModel):
            order_id: str
            product_name: str

        reg.SimpleSchemaRegistry.register("OrderSchema", Order)
        config = SchemaConfig(
            schema_name="OrderSchema",
            expects="dict",
            # Hypothetical V4 config with a lookup function
            data_mapping={
                "id": "order_id",
                "product_name": "lookup('products', data.product_id).name"
            }
        )
        data = {"id": "O987", "product_id": "P123"}

        # This will fail because the processor has no `lookup` function or I/O capability.
        processor.process(data=data, config=config, context=mock_context)


@pytest.mark.xfail(reason="V3 does not support custom validation rules defined in config.")
class TestScenarioComplexValidation:
    def test_cross_field_validation_from_config(self, processor, mock_context):
        """Tests applying a cross-field validation rule defined in the configuration."""
        class Loan(BaseModel):
            age: int
            term: int

        reg.SimpleSchemaRegistry.register("LoanSchema", Loan)
        config = SchemaConfig(
            schema_name="LoanSchema",
            expects="dict",
            data_mapping="__root__",
            # Hypothetical V4 config
            # validation_rules=["age + term <= 75"]
        )
        # This data is valid for the model but should fail the conceptual validation rule
        data = {"age": 50, "term": 30}

        # This test will pass the current V3 processor, but we expect it to fail in a future version.
        # The xfail marker indicates this is a desired future behavior.
        with pytest.raises(SectionBuilderError):
            processor.process(data=data, config=config, context=mock_context)


@pytest.mark.xfail(reason="V3 does not support post-processing or aggregation steps.")
class TestScenarioPostProcessing:
    def test_aggregation_as_post_processing_step(self, processor, mock_context):
        """Tests performing an aggregation step after validation."""
        class Transaction(BaseModel):
            currency: str
            amount: float

        reg.SimpleSchemaTegistry.register("TransactionSchema", Transaction)
        config = SchemaConfig(
            schema_name="TransactionSchema",
            expects="list.dicts",
            is_list=True,
            data_mapping="__root__",
            # Hypothetical V4 config
            # post_processing={"group_by": "currency", "aggregate": {"total": "sum(amount)"}}
        )
        data = [
            {"currency": "USD", "amount": 100.0},
            {"currency": "EUR", "amount": 50.0},
            {"currency": "USD", "amount": 75.5}
        ]

        result = processor.process(data=data, config=config, context=mock_context)

        # This will fail. The V3 processor returns a List[Transaction].
        # A V4 processor would return the aggregated dictionary.
        assert result == {"USD": 175.5, "EUR": 50.0}
