"""
Integration and Component Tests for the SyncBuilder (from adapter.py)

This test file validates the "section building" pipeline.
1.  `TestSyncBuilderComponents`: Unit tests for the individual components
    (Resolver, Transformer, Factory) in isolation.
2.  `TestSyncBuilderIntegration`: Integration test for the `SyncBuilder`
    orchestrating all components.

It uses real, concrete implementations for all of SyncBuilder's
dependencies (resolvers, transformers, strategies, factories, and models)
instead of mocks, thereby testing the full composite behavior.
"""

import pytest
from typing import Any, Dict, List, Optional, Callable, Type, Union
from pydantic import BaseModel, ValidationError
import pandas as pd
# --- Import Builder & Base ---
# from ..builders.sync_builder import SyncBuilder # (File from adapter.py)
# We will use the definition from adapter.py
from ..adapter.adapter import DisplaySectionAssembler # (This test implicitly tests this)
# from ..builders.base_builder import IFluidBuilder

# --- Import Registries ---
from ..registries import (
    ResponseIOTransformerRegistry,
    SectionFactoryRegistry
)

from ..registries.adapter import DataSourceResolverRegistry

# --- Import Config Models ---
from ..profiles.v3.profile_models import (
    SchemaConfig, 
    ViewConfig, 
    ResolverConfig, 
    DataSourceConfig, 
    TransformerConfig
)

# --- Import Exceptions ---
from ..exceptions import (
    SectionBuilderError, 
    DataSourceResolverNotFoundError, 
    PydanticValidationError
)

# --- Import Models (The "Payload" for the proxy) ---
from PyNast.services.resbuilder.models.internal import (
    InternalPayload, 
    InternalSuccessResponse, 
    GenericPayload,
    InternalResponse # Added for error case testing
)

# --- Import Models (The "Product" of the test) ---
# from ..models.base import DisplaySection



# --- Import Contracts (The "Input" for the test) ---
# from ..adapter.interfaces import IAdapterInput
from ..adapter.context import  ResponseAdapterContext




from . import mock_setup  as mock 


# ==================================================================
# --- 2. NEW Unit Test Class for Individual Components ---
# ==================================================================

from ..profiles.v3.profile_models import TransformerConfig
from ..transformers.typing import TypeValidator
from ..exceptions import TypeValidationFailure, TransformationError


# ==================================================================
# --- 2. NEW Unit Test Class for Individual Components (V2) ---
# ==================================================================

class TestResponseResolver:
    """
    Unit tests for the ResponseResolver component.
    """
    def setup_method(self):
        """
        Create common data structures needed for resolver tests.
        """
        self.raw_data = mock.MOCK_RAW_DATA
        self.records_df = mock.create_records_df(self.raw_data["raw_records"])
        payload = mock.DataFramePayload(data=self.records_df)
        self.proxy_input = mock.create_test_proxy(payload)
        self.data_source_config = DataSourceConfig(
            input_type="pd.DataFrame",
            output_type="records",
            source="response",
            path="self.payload.data"
        )

    def test_resolver_success(self):
        """
        Tests that the ResponseResolver correctly extracts the payload data
        from the IAdapterInput proxy using DotPathAccessor.
        """
        # Arrange
        from ..resolvers.resolvers import ResponseResolver
        resolver = ResponseResolver(self.data_source_config, self.proxy_input)
        
        # Act
        resolved_data = resolver.resolve()
        
        # Assert
        assert isinstance(resolved_data, pd.DataFrame)
        assert resolved_data.equals(self.records_df)

    def test_resolver_path_not_found(self):
        """
        Tests that ResponseResolver raises DataSourceResolutionError when the
        specified path does not exist in the data_context.
        """
        # Arrange
        from ..resolvers.resolvers import ResponseResolver
        from ..exceptions import DataSourceResolutionError
        
        non_existent_path_config = self.data_source_config.model_copy(deep=True)
        non_existent_path_config.path = "self.payload.non_existent_key"
        
        resolver = ResponseResolver(non_existent_path_config, self.proxy_input)
        
        # Act & Assert
        with pytest.raises(DataSourceResolutionError) as exc_info:
            resolver.resolve()
        
        assert "Failed to resolve data from path" in str(exc_info.value)


class TestDataFrameTransformer:
    """
    Unit tests for the DataFrameToRecordsTransformer component.
    """
    def setup_method(self):
        """
        Create common data structures needed for transformer tests.
        """
        self.raw_data = mock.MOCK_RAW_DATA
        self.records_df = mock.create_records_df(self.raw_data["raw_records"])
        self.proxy_input = mock.create_test_proxy(mock.DataFramePayload(data=self.records_df))

    def test_transformer_class_success(self):
        """
        Tests that DataFrameToRecordsTransformer correctly converts a pandas
        DataFrame into a dictionary of records.
        """
        # Arrange
        from ..transformers.transformers import DataFrameToRecordsTransformer

        input_df = self.records_df
        config = TransformerConfig(
            transformer_name="dataframe_to_records",
            consumes="pandas.DataFrame",
            produces="dict.records"
        )
        transformer = DataFrameToRecordsTransformer(config)

        # Act
        transformed_data = transformer.execute(input_df, self.proxy_input)

        # Assert
        assert "records" in transformed_data
        assert "columns" in transformed_data
        assert transformed_data["records"][0]["name"] == "Alice"
        assert transformed_data["columns"] == ["id", "name", "value"]

    def test_transformer_class_validation_fails(self):
        """
        Tests that the transformer's `validate` method raises a
        TransformationError if the input is not a DataFrame.
        """
        # Arrange
        from ..transformers.transformers import DataFrameToRecordsTransformer
        
        invalid_input = {"not": "a dataframe"}
        config = TransformerConfig(
            transformer_name="dataframe_to_records",
            consumes="pandas.DataFrame",
            produces="dict.records"
        )
        transformer = DataFrameToRecordsTransformer(config)

        # Act & Assert
        with pytest.raises(TransformationError) as exc_info:
            transformer.execute(invalid_input, self.proxy_input)
        
        assert "must be a pandas DataFrame" in str(exc_info.value)



class TestTypeValidator:
    """
    Unit tests for the TypeValidator utility.
    """
    def setup_method(self):
        """
        Create common data structures needed for component tests.
        """
        self.raw_data = mock.MOCK_RAW_DATA
        self.records_df = mock.create_records_df(self.raw_data["raw_records"])

    def test_type_validator_success(self):
        """
        Tests that TypeValidator correctly validates matching data and types.
        """
        # Arrange
        df_data = self.records_df
        dict_records_data = {"records": [{"id": 1}]}

        # Act & Assert (should not raise)
        TypeValidator.validate(df_data, "pandas.DataFrame")
        TypeValidator.validate(dict_records_data, "dict.records")
        TypeValidator.validate([1, 2], "list")
        TypeValidator.validate({"key": "value"}, "dict")

    def test_type_validator_dataframe_fails(self):
        """
        Tests that TypeValidator fails when expecting a DataFrame.
        """
        # Arrange
        invalid_data = ["not a dataframe"]

        # Act & Assert
        with pytest.raises(TypeValidationFailure) as exc_info:
            TypeValidator.validate(invalid_data, "pandas.DataFrame")
        
        assert "Input should be an instance of DataFrame" in str(exc_info.value)

    def test_type_validator_dict_records_fails(self):
        """
        Tests that TypeValidator fails for a malformed dict.records structure.
        """
        # Arrange
        invalid_data_1 = {"wrong_key": []} # Missing 'records' key
        invalid_data_2 = {"records": "not a list"} # 'records' is not a list

        # Act & Assert
        with pytest.raises(TypeValidationFailure):
            TypeValidator.validate(invalid_data_1, "dict.records")
        
        with pytest.raises(TypeValidationFailure):
            TypeValidator.validate(invalid_data_2, "dict.records")

    def test_type_validator_unknown_type_string_fails(self):
        """
        Tests that TypeValidator raises a TypeValidationFailure for an unregistered type string.
        """
        # Arrange
        data = {}

        # Act & Assert
        with pytest.raises(TypeValidationFailure) as exc_info:
            TypeValidator.validate(data, "unknown.type.string")
        
        assert "Unknown type identifier" in str(exc_info.value)



# ==================================================================
# --- 3. Pytest Test Class for SyncBuilder Integration ---
# ==================================================================


import pytest
from typing import Any, Dict, List, Optional, Callable, Type
from pydantic import BaseModel, ValidationError
import pandas as pd

from ..builders.sync_builder import SyncBuilder
from ..profiles.v3.profile_models import (
    ResponseProfile, SectionConfig, DataSourceConfig, ResolverConfig,
    TransformerConfig, SchemaConfig, ViewConfig
)
from ..transformers.transformers import DataFrameToRecordsTransformer
# from ..models.cview import CardViewSection
# from ..models.domain_schema import DataFrameTableSchema
from ..exceptions import (
    SectionBuilderError, TypeValidationFailure, TransformationError,
    DataSourceResolutionError
)
from ..resolvers.resolvers import ResponseResolver
from .. import registries as reg

from PyNast.services.resbuilder.models.internal import (
    InternalSuccessResponse, DataFramePayload
)
from ..adapter.context import ResponseAdapterContext

from . import mock_setup as mock




# ==================================================================
# --- 3. Pytest Test Class for SyncBuilder Integration (V2) ---
# ==================================================================

class TestSyncBuilderIntegration:
    """
    An integration test for the V2 SyncBuilder.

    It validates that the SyncBuilder can correctly orchestrate
    all its *real* (non-mocked) dependencies to build a
    final, validated Pydantic view model based on a ResponseProfileV2.
    """

    @classmethod
    def setup_class(cls):
        """
        Register all our real dependencies into the registries
        before any tests run.
        """
        reg.DataSourceResolverRegistry.register(
            "ResponseResolver",
            ResponseResolver
        )
        reg.ResponseIOTransformerRegistry.register(
            "dataframe_to_records",
            DataFrameToRecordsTransformer
        )

        reg.SimpleSchemaRegistry.register(
            "DataFrameTableSchema",
            mock.DataFrameTableSchema
        )

        

    @classmethod
    def teardown_class(cls):
        """
        Clear the registries after tests.
        """
        reg.DataSourceResolverRegistry._registry = {}
        reg.ResponseIOTransformerRegistry._registry = {}
        reg.SimpleSchemaRegistry._registry = {}


    def setup_method(self):
        """
        Create the raw data and the proxy input for each test.
        """
        self.raw_data = {
            "raw_records": [
                {"id": 1, "name": "Alice", "value": 100},
                {"id": 2, "name": "Bob", "value": 200}
            ]
        }

        self.record_df = mock.create_records_df(self.raw_data["raw_records"])
        self.transformed_record  = self.record_df.to_dict(orient="records")


        payload = DataFramePayload(data=self.record_df)
        internal_response = InternalSuccessResponse(
            message="Test Data",
            payload=payload,
            metadata={"response_profile": "test_profile"}
        )
        self.proxy_input = ResponseAdapterContext(internal_response)

        # --- Create the Config Objects for the Builder ---

        self.data_source_config = DataSourceConfig(
            source="response",
            path="self.payload.data"
        )

        self.resolver_config = ResolverConfig(
            resolver_name="ResponseResolver",
            resolver_kwargs={}
        )

        self.transformer_config = TransformerConfig(
            transformer_name="dataframe_to_records",
            consumes="pandas.DataFrame",
            produces="dict.records"
        )

        self.schema_config = SchemaConfig(
            schema_name="DataFrameTableSchema", # This should match the actual Pydantic model name
            expects="dict.records",
            data_field="records",
            
        )

        self.view_config = ViewConfig(
            view_type="record_view", 
            section_name="record_view",
            description="a simple test record view",
            metadata={"weight": 10}
        )

        self.section_config = SectionConfig(
            section_name="record_view",
            data_source=self.data_source_config,
            resolver=self.resolver_config,
            transformer_pipeline=[self.transformer_config],
            schema=self.schema_config,
            view=self.view_config
        )

        self.response_profile_v2 = ResponseProfile(
            profile_name="test_profile",
            client_sections_order = ["record_view"],
            section_configs={"record_view": self.section_config}
        )

    def test_full_build_success_path(self):
        """
        Tests the full, happy-path build process for V2 SyncBuilder,
        implicitly testing all composed components.
        """
        # Arrange
        AnyDisplaySection = Union[mock.RecordViewSection]
        sync_builder = SyncBuilder(self.proxy_input, 
                                   validator_union=AnyDisplaySection)

        sync_builder.with_resolver(self.data_source_config, self.resolver_config)
        assert self.record_df.equals(sync_builder._resolver.resolve())
        
        
        

        sync_builder.with_transformers([self.transformer_config])
        assert sync_builder._transformer_pipeline == [self.transformer_config]

        sync_builder.with_schema(self.schema_config)
        assert sync_builder._schema_config == self.schema_config

        sync_builder.with_view(self.view_config)         
        assert sync_builder._view_config == self.view_config
   

        # Act
  
        result = sync_builder.build()

        # Assert
        assert isinstance(result, list)
        assert len(result) == 1
        section_result = result[0]

        assert isinstance(section_result, mock.RecordViewSection)
        assert section_result.view_type == "record_view"
        assert section_result.weight == 10

        assert isinstance(section_result.tables, list)
        assert len(section_result.tables) == 1
        domain_table = section_result.tables[0]
        assert isinstance(domain_table, mock.DataFrameTableSchema)

        assert len(domain_table.records) == 2
        assert domain_table.records[0]["name"] == "Alice"
        assert domain_table.records[1]["id"] == 2
        assert domain_table.records[0]["value"] == 100


    def test_build_with_type_validation_failure(self):
        """
        Tests that the build process raises TypeValidationFailure
        when a data contract is violated.
        """
        # Arrange
        # Modify transformer_config to produce a type that doesn't match schema.expects
        invalid_transformer_config = self.transformer_config.model_copy(deep=True)
        invalid_transformer_config.produces = "list" # Expecting dict.records, but transformer produces list

        invalid_section_config = self.section_config.model_copy(deep=True)
        invalid_section_config.transformer_pipeline = [invalid_transformer_config]

        invalid_profile_v2 = self.response_profile_v2.model_copy(deep=True)
        invalid_profile_v2.sections = [invalid_section_config]

        sync_builder = SyncBuilder(
            profile=invalid_profile_v2,
            context=self.proxy_input
        )

        # Act & Assert
        with pytest.raises(TypeValidationFailure) as exc_info:
            sync_builder.build()

        assert "Type validation failed" in str(exc_info.value)
        assert "Expected type: dict.records, Actual type: list" in str(exc_info.value)

    def test_build_with_data_source_resolution_error(self):
        """
        Tests that the build process raises DataSourceResolutionError
        when the data source path is invalid.
        """
        # Arrange
        invalid_data_source_config = self.data_source_config.model_copy(deep=True)
        invalid_data_source_config.path = "self.payload.non_existent_path"

        invalid_section_config = self.section_config.model_copy(deep=True)
        invalid_section_config.data_source = invalid_data_source_config

        invalid_profile_v2 = self.response_profile_v2.model_copy(deep=True)
        invalid_profile_v2.sections = [invalid_section_config]

        sync_builder = SyncBuilder(
            profile=invalid_profile_v2,
            context=self.proxy_input
        )

        # Act & Assert
        with pytest.raises(DataSourceResolutionError) as exc_info:
            sync_builder.build()

        assert "Failed to resolve data from path" in str(exc_info.value)
