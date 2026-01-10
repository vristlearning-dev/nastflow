
"""
mock_setup.py

This module provides all the necessary mock data, Pydantic models, and V3
Response Profile configurations for the SectionBuilder integration tests.
It is designed to be a one-stop-shop for test setup, keeping the actual
test files clean and focused on logic.
"""
from __future__ import annotations
import pytest
from typing import Any, Dict, List, Literal, Union, Optional, Annotated
from unittest.mock import MagicMock, create_autospec
from pydantic import BaseModel, Field

from PyNast.ResponseAdapter.adapter.interfaces import IAdapterInput
from PyNast.ResponseAdapter.adapter.context import ResponseAdapterContext
from PyNast.ResponseAdapter.models import (
    InternalSuccessResponse,
    GenericPayload,
    DisplaySection,
    AnyDisplaySection,
)
from PyNast.ResponseAdapter.profiles import profile_models as pm
from PyNast.ResponseAdapter.adapter.adapter import (
    ResponseAdapter,
    ErrorTranslator,
    MetadataEnricher,
    ProfileFetcher,
    DisplaySectionAssembler,
)
from PyNast.ResponseAdapter.adapter.protocols import ISectionBuilderFactory, SectionBuilder


# =============================================================================
# 1. MOCK RAW DATA & INPUT CONTEXT
# =============================================================================

# This dictionary simulates a complex, nested data structure that might be
# returned by an internal application service. It contains data for all
# our test cases, including the titles for each section.
MOCK_API_RESPONSE_PAYLOAD = {
    "user": {
        "id": "user-123",
        "name": "John Doe",
        "email": "john.doe@example.com",
        "roles": ["admin", "editor"],
        "preferences": {
            "theme": "dark",
            "notifications": True,
        },
        "title": "User Profile Summary"  # Title for the user summary view
    },
    "project": {
        "id": "proj-abc",
        "name": "Project Phoenix",
        "title": "Main Project Dashboard", # Title for the dashboard view
        "metrics": {
            "health_score": 0.95,
            "active_issues": 12,
            "commit_velocity": 2.5,
            "last_updated": "2025-11-08T10:00:00Z",
        },
    },
    "active_users": {
        "title": "Active Users Table", # Title for the active users view
        "users": [
            {"id": "user-101", "name": "Alice", "status": "online"},
            {"id": "user-102", "name": "Bob", "status": "offline"},
            {"id": "user-103", "name": "Charlie", "status": "online"},
        ]
    },
    "system_status": "All systems operational",
}


internal_success_response = InternalSuccessResponse(
    message="user records successfully retrieved",
    payload=GenericPayload(data=MOCK_API_RESPONSE_PAYLOAD)
)


adapter_context = ResponseAdapterContext(internal_success_response)


# =============================================================================
# 2. MOCK PYDANTIC SCHEMAS & VIEW MODELS
# =============================================================================



# --- Target Schemas (output of SchemaProcessor) ---

class UserProfileSchema(BaseModel):
    """Domain model for a user's profile, now includes a title."""
    id: str
    name: str
    email: str
    theme: str
    title: str

class ProjectMetricsSchema(BaseModel):
    """Domain model for project metrics."""
    health: float = Field(..., alias="health_score")
    issues: int = Field(..., alias="active_issues")

class ProjectInfoSchema(BaseModel):
    """Domain model for basic project info, like the title."""
    title: str

class ActiveUserSchema(BaseModel):
    """Domain model for a single user in the active list."""
    id: str
    name: str
    status: str

class ActiveUserListSchema(BaseModel):
    """Domain model for the entire active user list, including a title."""
    title: str
    users: List[ActiveUserSchema]


# --- Final DisplaySection View Models (output of SectionBuilder) ---

class UserSummaryView(DisplaySection):
    """A simple view displaying a user's summary."""
    view_type: Literal['user_summary_view']
    title: str
    summary: UserProfileSchema

class ProjectDashboardView(DisplaySection):
    """A composite view combining user and project data."""
    view_type: Literal['project_dashboard_view']
    title: str
    user_info: UserProfileSchema
    project_metrics: ProjectMetricsSchema

class ActiveUsersTableView(DisplaySection):
    """A view displaying a table of active users."""
    view_type: Literal['active_users_table_view']
    title: str
    users: List[ActiveUserSchema]

# --- Tagged Union for Dynamic Validation ---

TestDisplaySectionUnion = Annotated[
    Union[
        UserSummaryView,
        ProjectDashboardView,
        ActiveUsersTableView,
    ],
    Field(discriminator="view_type")
]

# =============================================================================
# 3. V3 RESPONSE PROFILE CONFIGURATIONS
# =============================================================================



# --- Profile 1: Simple, Single-Provider Section ---
# Goal: Test the basic end-to-end flow.
USER_PROFILE_V3 = pm.ResponseProfile(
    profile_name="Simple User Profile",
    version="3.0",
    display_section_union=TestDisplaySectionUnion,
    client_sections_order=["user_summary"],
    section_configs={
        "user_summary": pm.SectionConfig(
            section_name="user_summary",
            data_providers={
                "main": pm.DataProviderConfig(
                    data_source=pm.DataSourceConfig(source="response", path="self.payload.data.user"),
                    resolver=pm.ResolverConfig(resolver_name="response_resolver"),
                    schema_config=pm.SchemaConfig(
                        schema_name="UserProfileSchema",
                        processor_name="default_schema_processor",
                        expects="dict",
                        data_mapping={
                            "id": "id",
                            "name": "name",
                            "email": "email",
                            "theme": "preferences.theme",
                            "title": "title", # Map the title
                        }
                    ),
                )
            },
            view=pm.ViewConfig(
                view_type="user_summary_view",
                # Map both the summary object and the title from the provider's output
                field_mapping={"summary": "main", "title": "main.title"},
                metadata={},
            ),
        )
    },
    default_next_action=None
)

# --- Profile 2: Composite Section from Two Providers ---
# Goal: Test that the assembler correctly combines outputs from multiple providers.
PROJECT_DASHBOARD_V3 = pm.ResponseProfile(
    profile_name="Composite Project Dashboard",
    version="3.0",
    display_section_union=TestDisplaySectionUnion,
    client_sections_order=["dashboard"],
    section_configs={
        "dashboard": pm.SectionConfig(
            section_name="dashboard",
            data_providers={
                "user_provider": pm.DataProviderConfig(
                    data_source=pm.DataSourceConfig(source="response", path="self.payload.data.user"),
                    resolver=pm.ResolverConfig(resolver_name="response_resolver"),
                    schema_config=pm.SchemaConfig(
                        schema_name="UserProfileSchema",
                        processor_name="default_schema_processor",
                        expects="dict",
                        data_mapping={
                            "id": "id",
                            "name": "name",
                            "email": "email",
                            "theme": "preferences.theme",
                            "title": "title",
                        }
                    ),
                ),
                "metrics_provider": pm.DataProviderConfig(
                    data_source=pm.DataSourceConfig(source="response", path="self.payload.data.project.metrics"),
                    resolver=pm.ResolverConfig(resolver_name="response_resolver"),
                    schema_config=pm.SchemaConfig(
                        schema_name="ProjectMetricsSchema",
                        processor_name="default_schema_processor",
                        expects="dict",
                        data_mapping="__root__"
                    ),
                ),
                "project_info_provider": pm.DataProviderConfig(
                    data_source=pm.DataSourceConfig(source="response", path="self.payload.data.project"),
                    resolver=pm.ResolverConfig(resolver_name="response_resolver"),
                    schema_config=pm.SchemaConfig(
                        schema_name="ProjectInfoSchema",
                        processor_name="default_schema_processor",
                        expects="dict",
                        data_mapping={"title": "title"}
                    ),
                ),
            },
            view=pm.ViewConfig(
                view_type="project_dashboard_view",
                field_mapping={
                    "user_info": "user_provider",
                    "project_metrics": "metrics_provider",
                    "title": "project_info_provider.title",
                },
                metadata={},
            ),
        )
    },
        default_next_action=None
)

# --- Profile 3: List-Based Section ---
# Goal: Test the SchemaProcessor's ability to handle lists of items.
ACTIVE_USERS_V3 = pm.ResponseProfile(
    profile_name="Active Users List",
    version="3.0",
    display_section_union=TestDisplaySectionUnion,
    client_sections_order=["user_table"],
    section_configs={
        "user_table": pm.SectionConfig(
            section_name="user_table",
            data_providers={
                "user_list_provider": pm.DataProviderConfig(
                    data_source=pm.DataSourceConfig(source="response", path="self.payload.data.active_users"),
                    resolver=pm.ResolverConfig(resolver_name="response_resolver"),
                    schema_config=pm.SchemaConfig(
                        # Use the new schema that includes the title
                        schema_name="ActiveUserListSchema",
                        processor_name="default_schema_processor",
                        expects="dict",
                        # Map the title and the list of users
                        data_mapping={
                            "title": "title",
                            "users": "users"
                        }
                    ),
                )
            },
            view=pm.ViewConfig(
                view_type="active_users_table_view",
                # Map the title and users from the single provider's output
                field_mapping={
                    "users": "user_list_provider.users",
                    "title": "user_list_provider.title"
                },
                metadata={},
            ),
        )
    },
        default_next_action=None
)


# =============================================================================
# 4. MOCK ADAPTER INPUT & PYTEST FIXTURES
# =============================================================================



class MockAdapterInput(IAdapterInput):
    """A flexible mock implementation of IAdapterInput for testing."""
    def __init__(self, metadata: dict, is_error_flag: bool = False, error_data: Optional[dict] = None, message: Optional[str] = None, section_context: Optional[MagicMock] = None, internal_payload: Optional[MagicMock] = None, internal_response: Optional[MagicMock] = None):
        self._metadata = metadata
        self._is_error_flag = is_error_flag
        self._error_data = error_data
        self._message = message
        self._section_context = section_context or MagicMock()
        self._internal_payload_mock = internal_payload or MagicMock()
        self._internal_response_mock = internal_response or MagicMock()

    @property
    def metadata(self) -> Dict[str, Any]:
        return self._metadata

    def is_error(self) -> bool:
        return self._is_error_flag

    def get_error_data(self) -> Dict[str, Any]:
        return self._error_data if self._error_data is not None else {}

    @property
    def message(self) -> str:
        # IAdapterInput expects str, not Optional[str]
        return self._message if self._message is not None else ""

    @property
    def section_context(self) -> Any: # Should be ISectionContext, but Any is fine for mock
        return self._section_context

    # --- Implement IAdapterInput abstract methods ---

    def get_data_source(self, source_name: str) -> Any:
        """Mock implementation: returns a MagicMock or configured data based on source_name."""
        if source_name == "response":
            return self._internal_response_mock
        return MagicMock(name=f"MockDataSource_{source_name}")

    def get_config_value(self, config_path: str) -> Any:
        """Mock implementation: returns a MagicMock for the config value."""
        return MagicMock(name=f"MockConfigValue_{config_path}")

    @property
    def internal_payload(self) -> Optional[MagicMock]:
        return self._internal_payload_mock

    @property
    def internal_response(self) -> Optional[MagicMock]:
        return self._internal_response_mock


@pytest.fixture
def mock_profile_fetcher_fixture() -> MagicMock:
    """Provides a mocked ProfileFetcher."""
    mock_registry = MagicMock()
    # We mock the instance of the fetcher, not just its methods
    fetcher = create_autospec(ProfileFetcher(mock_registry), instance=True)
    return fetcher

@pytest.fixture
def mock_section_assembler_fixture() -> MagicMock:
    """Provides a mocked DisplaySectionAssembler."""
    mock_builder_factory = create_autospec(ISectionBuilderFactory, instance=True)
    assembler = create_autospec(DisplaySectionAssembler(mock_builder_factory), instance=True)
    
    # Configure a default return value for the build method
    mock_section = MagicMock(spec=AnyDisplaySection)
    assembler.assemble_sections.return_value = [mock_section]
    return assembler

@pytest.fixture
def metadata_enricher_fixture() -> MetadataEnricher:
    """Provides a real instance of MetadataEnricher."""
    return MetadataEnricher()

@pytest.fixture
def error_translator_fixture() -> ErrorTranslator:
    """Provides a real instance of ErrorTranslator."""
    return ErrorTranslator()

@pytest.fixture
def response_adapter_fixture(
    mock_profile_fetcher_fixture: MagicMock,
    mock_section_assembler_fixture: MagicMock,
    metadata_enricher_fixture: MetadataEnricher,
    error_translator_fixture: ErrorTranslator,
) -> ResponseAdapter:
    """
    Provides a fully assembled ResponseAdapter with real and mocked dependencies.
    """
    return ResponseAdapter(
        profile_fetcher=mock_profile_fetcher_fixture,
        section_assembler=mock_section_assembler_fixture,
        metadata_enricher=metadata_enricher_fixture,
        error_translator=error_translator_fixture,
    )