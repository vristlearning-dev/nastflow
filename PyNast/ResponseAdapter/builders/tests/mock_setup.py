
"""
mock_setup.py

This module provides all the necessary mock data, Pydantic models, and V3
Response Profile configurations for the SectionBuilder integration tests.
It is designed to be a one-stop-shop for test setup, keeping the actual
test files clean and focused on logic.
"""
from __future__ import annotations
from typing import Any, Dict, Optional, Annotated
from pydantic import Field

from PyNast.ResponseAdapter.adapter.interfaces import IAdapterInput
from PyNast.ResponseAdapter.adapter.context import ResponseAdapterContext
from PyNast.ResponseAdapter.models.response.internal import InternalSuccessResponse, InternalErrorResponse, GenericPayload
from PyNast.ResponseAdapter.profiles.v3.profile_models import TaggedUnion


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

from typing import List, Literal, Union, Annotated
from pydantic import BaseModel, Field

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

class UserSummaryView(BaseModel):
    """A simple view displaying a user's summary."""
    view_type: Literal['user_summary_view']
    title: str
    summary: UserProfileSchema

class ProjectDashboardView(BaseModel):
    """A composite view combining user and project data."""
    view_type: Literal['project_dashboard_view']
    title: str
    user_info: UserProfileSchema
    project_metrics: ProjectMetricsSchema

class ActiveUsersTableView(BaseModel):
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

from PyNast.ResponseAdapter.profiles.v3 import profile_models as pm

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
