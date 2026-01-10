import pytest
from unittest.mock import Mock, call
from pydantic import BaseModel, Field
from typing import List

from ..section_build_strategy import DefaultSectionBuildStrategy
from ..interfaces import ISchemaProcessor, IViewAssembler
from ..profile_models import SectionConfig, DataProviderConfig, SchemaConfig, ViewConfig, DataSourceConfig, ResolverConfig
# ... other necessary mock imports

# --- Mock Models ---
class MockProjectSummary(BaseModel):
    name: str

class MockIssueList(BaseModel):
    issues: list = []

class MockProjectWidget(BaseModel):
    view_type: str
    summary: MockProjectSummary
    blockers: MockIssueList

# --- Test Class ---
class TestDefaultSectionBuildStrategy:

    def setup_method(self):
        self.mock_schema_processor = Mock(spec=ISchemaProcessor)
        self.mock_view_assembler = Mock(spec=IViewAssembler)
        self.mock_resolver_registry = Mock()
        self.mock_transformer_registry = Mock()

        # Instantiate the Director with mock strategies and registries
        self.director = DefaultSectionBuildStrategy(
            schema_processor=self.mock_schema_processor,
            view_assembler=self.mock_view_assembler,
            resolver_registry=self.mock_resolver_registry,
            transformer_registry=self.mock_transformer_registry
        )

        # --- Mock Data and Configs ---
        self.mock_context = Mock()
      
        # Define mock domain model outputs
        self.summary_model = MockProjectSummary(name="Test Project")
        self.issues_model = MockIssueList(issues=["Bug #1"])

        # Define a composite V3 config
        self.v3_config = SectionConfig(
            section_name="test_widget",
            view=ViewConfig(
                view_type="project_widget",
                field_mapping={
                    "summary_provider": "summary",
                    "blocker_provider": "blockers"
                }
            ),
            data_providers={
                "summary_provider": DataProviderConfig(
                    data_source=DataSourceConfig(source="response", path="self.payload.summary"), 
                    resolver=ResolverConfig(resolver_name="mock_resolver_summary"), 
                    schema=SchemaConfig(schema_name="ProjectSummary", expects="dict", data_mapping="__root__")
                ),
                "blocker_provider": DataProviderConfig(
                    data_source=DataSourceConfig(source="response", path="self.payload.blockers"), 
                    resolver=ResolverConfig(resolver_name="mock_resolver_blocker"), 
                    schema=SchemaConfig(schema_name="IssueList", expects="dict", data_mapping={"issues": "data"})
                )
            }
        )
      
        # Configure mock strategy return values
        self.mock_schema_processor.process.side_effect = [
            self.summary_model, # Return value for first call
            self.issues_model   # Return value for second call
        ]
      
        self.mock_view_assembler.assemble.return_value = {
            "summary": self.summary_model,
            "blockers": self.issues_model
        }

    def test_build_section_orchestration(self):
        """
        Tests that the DefaultSectionBuildStrategy correctly orchestrates
        the entire build process for a composite section.
        """
        # ARRANGE
        # Mock the resolver
        mock_resolver_instance = Mock()
        mock_resolver_instance.resolve.side_effect = [
            {"name": "Test Project"}, # Raw data from summary_provider
            {"data": [{"id": "Bug #1"}]}      # Raw data from blocker_provider
        ]
        self.mock_resolver_registry.get.return_value.return_value = mock_resolver_instance

        # Mock the transformer
        mock_transformer_instance = Mock()
        mock_transformer_instance.execute.side_effect = [
            {"name": "Test Project"}, # Assume transformer passes data through for summary
            {"data": [{"id": "Bug #1"}]}      # Assume transformer passes data through for blockers
        ]
        self.mock_transformer_registry.get.return_value.return_value = mock_transformer_instance

        # ACT
        # Run the build process
        result = self.director.build_section(
            config=self.v3_config,
            context=self.mock_context,
            validator_union=MockProjectWidget # Use our mock view model for validation
        )

        # ASSERT
      
        # 1. Verify the final result
        assert isinstance(result, MockProjectWidget)
        assert result.summary.name == "Test Project"
        assert result.blockers.issues == ["Bug #1"]

        # 2. Verify SchemaProcessor was called correctly (once for each provider)
        assert self.mock_schema_processor.process.call_count == 2
        self.mock_schema_processor.process.assert_has_calls([
            call(
                data={"name": "Test Project"}, 
                config=self.v3_config.data_providers["summary_provider"].schema, 
                context=self.mock_context
            ),
            call(
                data={"data": [{"id": "Bug #1"}]}, 
                config=self.v3_config.data_providers["blocker_provider"].schema, 
                context=self.mock_context
            )
        ])

        # 3. Verify ViewAssembler was called once with the collected results
        self.mock_view_assembler.assemble.assert_called_once_with(
            domain_models={
                "summary_provider": self.summary_model,
                "blocker_provider": self.issues_model
            },
            config=self.v3_config.view
        )


    # WARNING: from this test i have found out that our exception handling related to 
    # registries are not well defined and handled.
    def test_build_section_provider_pipeline_exception_handling(self):
        """
        Tests that exceptions during the provider pipeline are caught and re-raised
        with additional context.
        """
        # ARRANGE
        self.mock_resolver_registry.get.side_effect = Exception("Resolver lookup failed")

        # ACT & ASSERT
        with pytest.raises(Exception, match="Failed to instantiate or run resolver 'mock_resolver_summary'"):
            self.director.build_section(
                config=self.v3_config,
                context=self.mock_context,
                validator_union=MockProjectWidget
            )

    def test_build_section_schema_processor_exception_handling(self):
        """
        Tests that exceptions during schema processing are caught and re-raised
        with additional context.
        """
        # ARRANGE
        # Mock the resolver and transformer to run successfully
        mock_resolver_instance = Mock()
        mock_resolver_instance.resolve.return_value = {"name": "Test Project"}
        self.mock_resolver_registry.get.side_effect = [
            Mock(return_value=mock_resolver_instance), # For summary_provider
            Mock(return_value=mock_resolver_instance)  # For blocker_provider
        ]
        mock_transformer_instance = Mock()
        mock_transformer_instance.execute.return_value = {"name": "Test Project"}
        self.mock_transformer_registry.get.return_value.return_value = mock_transformer_instance

        self.mock_schema_processor.process.side_effect = Exception("Schema processing failed")

        # ACT & ASSERT
        with pytest.raises(Exception, match="Failed in data provider 'summary_provider': Schema processing failed"):
            self.director.build_section(
                config=self.v3_config,
                context=self.mock_context,
                validator_union=MockProjectWidget
            )

    def test_build_section_view_assembler_exception_handling(self):
        """
        Tests that exceptions during view assembly are caught and re-raised
        with additional context.
        """
        # ARRANGE
        # Mock the resolver and transformer to run successfully
        mock_resolver_instance = Mock()
        mock_resolver_instance.resolve.side_effect = [{"name": "Test Project"}, [{"id": "Bug #1"}]]
        self.mock_resolver_registry.get.side_effect = [
            Mock(return_value=mock_resolver_instance), # For summary_provider
            Mock(return_value=mock_resolver_instance)  # For blocker_provider
        ]
        mock_transformer_instance = Mock()
        mock_transformer_instance.execute.side_effect = [{"name": "Test Project"}, [{"id": "Bug #1"}]]
        self.mock_transformer_registry.get.return_value.return_value = mock_transformer_instance

        self.mock_view_assembler.assemble.side_effect = Exception("View assembly failed")

        # ACT & ASSERT
        with pytest.raises(Exception, match="Failed during ViewAssembler step: View assembly failed"):
            self.director.build_section(
                config=self.v3_config,
                context=self.mock_context,
                validator_union=MockProjectWidget
            )

    def test_build_section_final_validation_exception_handling(self):
        """
        Tests that exceptions during final DisplaySection validation are caught
        and re-raised with additional context.
        """
        # ARRANGE
        # Mock the resolver and transformer to run successfully
        mock_resolver_instance = Mock()
        mock_resolver_instance.resolve.side_effect = [{"name": "Test Project"}, [{"id": "Bug #1"}]]
        self.mock_resolver_registry.get.side_effect = [
            Mock(return_value=mock_resolver_instance), # For summary_provider
            Mock(return_value=mock_resolver_instance)  # For blocker_provider
        ]
        mock_transformer_instance = Mock()
        mock_transformer_instance.execute.side_effect = [{"name": "Test Project"}, [{"id": "Bug #1"}]]
        self.mock_transformer_registry.get.return_value.return_value = mock_transformer_instance

        # Make the view assembler return data that won't pass validation
        self.mock_view_assembler.assemble.return_value = {"invalid_field": "data"}

        # ACT & ASSERT
        with pytest.raises(Exception, match="Final validation failed for view_type 'project_widget'"):
            self.director.build_section(
                config=self.v3_config,
                context=self.mock_context,
                validator_union=MockProjectWidget
            )

    def test_build_section_with_single_data_provider(self):
        """
        Tests the orchestration with a single data provider.
        """
        # ARRANGE
        single_provider_config = SectionConfig(
            section_name="single_widget",
            view=ViewConfig(
                view_type="single_item_widget",
                field_mapping={
                    "summary_provider": "summary"
                }
            ),
            data_providers={
                "summary_provider": DataProviderConfig(
                    data_source=DataSourceConfig(source="response", path="self.payload.summary"), 
                    resolver=ResolverConfig(resolver_name="mock_resolver_summary"), 
                    schema=SchemaConfig(schema_name="ProjectSummary", expects="dict", data_mapping="__root__")
                )
            }
        )
        
        # Mock the resolver and transformer
        mock_resolver_instance = Mock()
        mock_resolver_instance.resolve.return_value = {"name": "Single Item"}
        self.mock_resolver_registry.get.return_value.return_value = mock_resolver_instance
        mock_transformer_instance = Mock()
        mock_transformer_instance.execute.return_value = {"name": "Single Item"}
        self.mock_transformer_registry.get.return_value.return_value = mock_transformer_instance

        self.mock_schema_processor.process.side_effect = [MockProjectSummary(name="Single Item")]
        self.mock_view_assembler.assemble.return_value = {"summary": MockProjectSummary(name="Single Item")}

        class MockSingleItemWidget(BaseModel):
            view_type: str
            summary: MockProjectSummary

        # ACT
        result = self.director.build_section(
            config=single_provider_config,
            context=self.mock_context,
            validator_union=MockSingleItemWidget
        )

        # ASSERT
        assert isinstance(result, MockSingleItemWidget)
        assert result.summary.name == "Single Item"
        self.mock_schema_processor.process.assert_called_once()
        self.mock_view_assembler.assemble.assert_called_once()

    # WARNING: if there is no data source provider is configured then it must raise error 
    # or log some warning if error is not required  
    def test_build_section_with_empty_data_providers(self):
        """
        Tests that the build process handles an empty data_providers dictionary.
        """
        # ARRANGE
        empty_providers_config = SectionConfig(
            section_name="empty_widget",
            view=ViewConfig(
                view_type="empty_widget_type",
                field_mapping={}
            ),
            data_providers={}
        )

        class MockEmptyWidget(BaseModel):
            view_type: str

        # ACT
        result = self.director.build_section(
            config=empty_providers_config,
            context=self.mock_context,
            validator_union=MockEmptyWidget
        )

        # ASSERT
        assert isinstance(result, MockEmptyWidget)
        assert result.view_type == "empty_widget_type"
        self.mock_schema_processor.process.assert_not_called()
        self.mock_view_assembler.assemble.assert_called_once_with(
            domain_models={},
            config=empty_providers_config.view
        )

    def test_build_section_with_multiple_data_providers_and_different_types(self):
        """
        Tests orchestration with multiple data providers returning different types (BaseModel and List[BaseModel]).
        """
        # ARRANGE
        class MockDetail(BaseModel):
            id: int

        class MockDetailsList(BaseModel):
            details: List[MockDetail]

        class MockCompositeWidget(BaseModel):
            view_type: str
            summary: MockProjectSummary
            details: MockDetailsList

        composite_config = SectionConfig(
            section_name="composite_widget",
            view=ViewConfig(
                view_type="composite_widget_type",
                field_mapping={
                    "summary_provider": "summary",
                    "details_provider": "details"
                }
            ),
            data_providers={
                "summary_provider": DataProviderConfig(
                    data_source=DataSourceConfig(source="response", path="self.payload.summary"), 
                    resolver=ResolverConfig(resolver_name="mock_resolver_summary"), 
                    schema=SchemaConfig(schema_name="ProjectSummary", expects="dict", data_mapping="__root__")
                ),
                "details_provider": DataProviderConfig(
                    data_source=DataSourceConfig(source="response", path="self.payload.details"), 
                    resolver=ResolverConfig(resolver_name="mock_resolver_details"), 
                    schema=SchemaConfig(schema_name="DetailsList", expects="dict", data_mapping={"details": "data"})
                )
            }
        )

        mock_summary_data = {"name": "Complex Project"}
        mock_details_data = {"data": [{"id": 1}, {"id": 2}]}

        mock_summary_model = MockProjectSummary(name="Complex Project")
        mock_details_model = MockDetailsList(details=[MockDetail(id=1), MockDetail(id=2)])

        # Mock the resolver and transformer
        mock_resolver_instance = Mock()
        mock_resolver_instance.resolve.side_effect = [mock_summary_data, mock_details_data]
        self.mock_resolver_registry.get.return_value.return_value = mock_resolver_instance
        
        mock_transformer_instance = Mock()
        mock_transformer_instance.execute.side_effect = [mock_summary_data, mock_details_data]
        self.mock_transformer_registry.get.return_value.return_value = mock_transformer_instance

        self.mock_schema_processor.process.side_effect = [
            mock_summary_model,
            mock_details_model
        ]
        self.mock_view_assembler.assemble.return_value = {
            "summary": mock_summary_model,
            "details": mock_details_model
        }

        # ACT
        result = self.director.build_section(
            config=composite_config,
            context=self.mock_context,
            validator_union=MockCompositeWidget
        )

        # ASSERT
        assert isinstance(result, MockCompositeWidget)
        assert result.summary.name == "Complex Project"
        assert len(result.details.details) == 2
        assert result.details.details[0].id == 1
        assert result.details.details[1].id == 2

        self.mock_schema_processor.process.assert_has_calls([
            call(
                data=mock_summary_data,
                config=composite_config.data_providers["summary_provider"].schema,
                context=self.mock_context
            ),
            call(
                data=mock_details_data,
                config=composite_config.data_providers["details_provider"].schema,
                context=self.mock_context
            )
        ])
        self.mock_view_assembler.assemble.assert_called_once_with(
            domain_models={
                "summary_provider": mock_summary_model,
                "details_provider": mock_details_model
            },
            config=composite_config.view
        )

    def test_build_section_transformer_pipeline_exception_handling(self):
        """
        Tests that exceptions during the transformer pipeline are caught and re-raised
        with additional context.
        """
        # ARRANGE
        # Add a transformer to the config for the summary_provider
        from PyNast.ResponseAdapter.profiles.v3.profile_models import TransformerConfig
        self.v3_config.data_providers["summary_provider"].transformer_pipeline.append(
            TransformerConfig(transformer_name="test_transformer", consumes="dict", produces="dict")
        )

        # Mock the resolver to succeed
        mock_resolver_instance = Mock()
        mock_resolver_instance.resolve.return_value = {"name": "Test Project"}
        self.mock_resolver_registry.get.return_value.return_value = mock_resolver_instance

        # Mock the transformer registry to fail on lookup
        self.mock_transformer_registry.get.side_effect = Exception("Transformer lookup failed")

        # ACT & ASSERT
        with pytest.raises(Exception, match="*.step 0 ('test_transformer')") as exc_info:
            self.director.build_section(
                config=self.v3_config,
                context=self.mock_context,
                validator_union=MockProjectWidget
            )
        # Check for the nested error message
        assert "An unexpected error occurred in pipeline step 0 ('test_transformer')" in str(exc_info.value)