
"""
test_section_builder_integration.py

This module contains the integration tests for the V3 SectionBuilder.
It validates that the SectionBuilder, along with all its real V3 strategy
components (BuildStrategy, SchemaProcessor, ViewAssembler) and registries,
work together correctly in an end-to-end fashion.
"""
from __future__ import annotations
import pytest

# --- Import all mock data, models, and profiles ---
from .mock_setup import (
    adapter_context,
    UserProfileSchema,
    ProjectMetricsSchema,
    ProjectInfoSchema,
    ActiveUserSchema,
    ActiveUserListSchema,
    TestDisplaySectionUnion,
    USER_PROFILE_V3,
    PROJECT_DASHBOARD_V3,
    ACTIVE_USERS_V3,
)

# --- Import REAL V3 Components to be tested ---
from PyNast.ResponseAdapter.builders import SectionBuilder
from PyNast.ResponseAdapter.profiles.v3.section_build_strategy import DefaultSectionBuildStrategy
from PyNast.ResponseAdapter.profiles.v3.schema_processor import DefaultSchemaProcessor
from PyNast.ResponseAdapter.profiles.v3.view_assembler import DefaultViewAssembler

# --- Import REAL Registries and concrete components to register ---
from PyNast.ResponseAdapter import registries as reg
from PyNast.ResponseAdapter.resolvers import resolvers as res

class TestSectionBuilderIntegration:
    """
    Integration test suite for the V3 SectionBuilder.
    
    The `setup_method` acts as the "Composition Root" for the test,
    instantiating and connecting all the real V3 components, just as the
    main application would.
    """

    def setup_method(self, method):
        """
        Prepares the test environment by setting up the full V3 component
        and registry ecosystem, following the application's actual
        Dependency Injection pattern.
        """
        # 1. Instantiate the registries that are actually used for lookups
        self.resolver_registry = reg.DataSourceResolverRegistry()
        self.schema_registry = reg.SimpleSchemaRegistry()
        self.transformer_registry = reg.ResponseIOTransformerRegistry()

        # 2. Register all required components
        self.resolver_registry.register("response_resolver", res.ResponseResolver)
        self.schema_registry.register("UserProfileSchema", UserProfileSchema)
        self.schema_registry.register("ProjectMetricsSchema", ProjectMetricsSchema)
        self.schema_registry.register("ActiveUserSchema", ActiveUserSchema)
        self.schema_registry.register("ProjectInfoSchema", ProjectInfoSchema)
        self.schema_registry.register("ActiveUserListSchema", ActiveUserListSchema)
        

        # 3. Directly instantiate the strategy components (Dependency Injection)
        #    - There are no registries for these; they are injected.
        schema_processor_instance = DefaultSchemaProcessor()
        view_assembler_instance = DefaultViewAssembler()

        # 4. Instantiate the main build strategy, injecting its dependencies
        self.build_strategy = DefaultSectionBuildStrategy(
            schema_processor=schema_processor_instance,
            view_assembler=view_assembler_instance,
            resolver_registry=self.resolver_registry,
            transformer_registry=self.transformer_registry
        )

        # 5. Instantiate the SectionBuilder, injecting the adapter context and build strategy
        self.builder = SectionBuilder(
            ctx=adapter_context, 
            build_strategy=self.build_strategy
        )

    def teardown_method(self, method):
        """Clears all registry instances to ensure test isolation."""
        self.resolver_registry.unregister("response_resolver")
        self.schema_registry.unregister("UserProfileSchema")
        self.schema_registry.unregister("ProjectMetricsSchema")
        self.schema_registry.unregister("ProjectInfoSchema")
        self.schema_registry.unregister("ActiveUserSchema")
        self.schema_registry.unregister("ActiveUserListSchema")

    def test_build_simple_user_profile_section(self):
        """
        Tests the end-to-end build process for a simple, single-provider
        section configuration.
        
        Validates:
        - Correctly resolves data using BasicResolver.
        - Processes data with DefaultSchemaProcessor.
        - Assembles the final view with DefaultViewAssembler.
        - Validates the final output against the correct DisplaySection model.
        """
        # 1. Get the specific section config from the imported profile
        section_config = USER_PROFILE_V3.section_configs["user_summary"]

        # 2. Execute the build process
        result = self.builder.with_config(section_config).build(
            validator_union=TestDisplaySectionUnion
        )

        # 3. Assert the final output
        assert result is not None
        # Assert correct view model type and content
        from .mock_setup import UserSummaryView
        assert isinstance(result, UserSummaryView)
        assert result.view_type == 'user_summary_view'
        assert result.title == "User Profile Summary"
        
        # Assert correct schema processing and data mapping
        summary = result.summary
        assert summary.id == "user-123"
        assert summary.name == "John Doe"
        assert summary.email == "john.doe@example.com"
        
        # Assert that aliased field mapping worked correctly
        assert summary.theme == "dark"

        print(result.model_dump_json(indent=2))

    def test_build_composite_dashboard_section(self):
        """
        Tests the build process for a composite section that sources its
        data from two different data providers.
        
        Validates:
        - The orchestrator correctly runs multiple data providers.
        - The ViewAssembler correctly maps the output of each provider
          to the appropriate field in the final view model.
        """
        # 1. Get the specific section config from the imported profile
        section_config = PROJECT_DASHBOARD_V3.section_configs["dashboard"]

        # 2. Execute the build process
        result = self.builder.with_config(section_config).build(
            validator_union=TestDisplaySectionUnion
        )

        # 3. Assert the final output
        assert result is not None
        from .mock_setup import ProjectDashboardView
        assert isinstance(result, ProjectDashboardView)
        assert result.view_type == 'project_dashboard_view'
        assert result.title == "Main Project Dashboard"

        # 4. Assert data from BOTH providers was correctly assembled
        # Assert data from the 'user_provider'
        user_info = result.user_info
        assert user_info.id == "user-123"
        assert user_info.name == "John Doe"

        # Assert data from the 'metrics_provider'
        metrics = result.project_metrics
        assert metrics.health == 0.95
        assert metrics.issues == 12

        print(result.model_dump_json(indent=2))


    def test_build_list_based_active_users_section(self):
        """
        Tests the build process for a section that is based on a list of items.
        
        Validates:
        - The SchemaProcessor correctly identifies and processes a list when
          `is_list=True` is set in the SchemaConfig.
        - Each item in the list is validated against the specified schema.
        - The final view model contains the complete, validated list.
        """
        # 1. Get the specific section config from the imported profile
        section_config = ACTIVE_USERS_V3.section_configs["user_table"]

        # 2. Execute the build process
        result = self.builder.with_config(section_config).build(
            validator_union=TestDisplaySectionUnion
        )

        # 3. Assert the final output
        assert result is not None
        from .mock_setup import ActiveUsersTableView, ActiveUserSchema
        assert isinstance(result, ActiveUsersTableView)
        assert result.view_type == 'active_users_table_view'
        assert result.title == "Active Users Table"

        # 4. Assert the list content is correct
        users_list = result.users
        assert isinstance(users_list, list)
        assert len(users_list) == 3
        
        # Spot-check the content of the validated list items
        assert isinstance(users_list[0], ActiveUserSchema)
        assert users_list[0].id == "user-101"
        assert users_list[0].name == "Alice"
        assert users_list[0].status == "online"
        
        assert users_list[2].id == "user-103"
        assert users_list[2].name == "Charlie"
        assert users_list[2].status == "online"

        print(result.model_dump_json(indent=2))

