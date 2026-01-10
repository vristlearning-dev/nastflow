"""
Test and Example Response Profiles
==================================

This module serves as a centralized repository for test data related to the
V3 Response Engine. It contains all the necessary components to build and
validate response profiles in a testing environment, including:

1.  **Domain Schemas**: Pydantic models representing clean, validated data
    structures (e.g., `UserProfileSchema`).
2.  **View Models**: Concrete `DisplaySection` implementations that define the
    final shape of UI components (e.g., `UserDashboardView`).
3.  **Raw Profile Dictionaries**: JSON-serializable dictionaries that mimic
    the structure of profiles loaded from files (e.g., YAML or JSON).
4.  **Factory Functions**: Lazy-loading factory functions (`get_profile_instance`, `response_profile_factory`) to
    conveniently parse and cache profile instances.

The primary goal is to provide a self-contained, easy-to-use set of mocks
for writing unit and integration tests for the response engine.

-------------------------------------------------------------------------------
How to Use This Module in Tests
-------------------------------------------------------------------------------

This module is designed to be used in your test suite to simulate the
configuration and execution of the response engine.

### **Option A: Using the Lazy Factory (`get_profile_instance`) (Recommended)**

The `get_profile_instance` function is the most convenient way to get a
validated `ResponseProfile` instance. It lazily parses the raw dictionary
on the first request and caches the result for subsequent calls, improving
test performance by avoiding redundant parsing.

```python
# In your test file
from ..profiles._test_profiles import get_profile_instance, UserProfileSchema
from ..profiles.v3.profile_models import ResponseProfile
from ..registries.pydantic import PydanticRegistryManager # Or a mock registry
import pytest

# 1. Register necessary schemas (typically done once in a test setup/fixture)
schema_registry = PydanticRegistryManager()
schema_registry.register("UserProfileSchema", UserProfileSchema)
# ... register other schemas as needed by your profile ...

# 2. Get the parsed and cached profile instance
try:
    parsed_profile = get_profile_instance("user_dashboard_profile")
except (KeyError, ValidationError) as e:
    pytest.fail(f"Failed to get or validate test profile: {e}")

# 3. Use the profile in your test
# section_config = parsed_profile.section_configs["user_dashboard"]
# ...
```

### **Option B: Manual Loading and Parsing**

If you need to modify the raw profile dictionary before parsing, you can
import it directly from `DEFINED_PROFILES_RAW`.

```python
# In your test file
from ..profiles._test_profiles import DEFINED_PROFILES_RAW
from ..profiles.v3.profile_models import ResponseProfile
import pytest

# 1. Get the raw dictionary
profile_dict = DEFINED_PROFILES_RAW["user_dashboard_profile"].copy()

# (Optional) Modify the dictionary for a specific test case
# profile_dict["section_configs"]["user_dashboard"]["view"]["view_type"] = "a_different_view"

# 2. Parse the dictionary into a validated Pydantic model
try:
    parsed_profile = ResponseProfile.model_validate(profile_dict)
except ValidationError as e:
    pytest.fail(f"Manual parsing of profile failed: {e}")

# 3. Use the profile in your test...
```

### **Option C: Using `response_profile_factory` for Ad-Hoc Profiles**

The `response_profile_factory` function allows you to create a `ResponseProfile`
instance from any raw dictionary payload, which is useful for testing custom
or dynamically generated profile configurations that are not part of
`DEFINED_PROFILES_RAW`.

```python
# In your test file
from ..profiles._test_profiles import response_profile_factory
from ..profiles.v3.profile_models import ResponseProfile
import pytest

# Define an ad-hoc raw profile dictionary
custom_profile_dict = {
    "profile_name": "custom_test_profile",
    "version": "3.0",
    "client_sections_order": ["custom_section"],
    "section_configs": {
        "custom_section": {
            "section_name": "custom_section",
            "view": {
                "view_type": "user_card_view", # Assuming UserCardView is registered
                "field_mapping": {"user": "custom_user_provider"}
            },
            "data_providers": {
                "custom_user_provider": {
                    "data_source": {"source": "response", "path": "self.payload.some_user_data"},
                    "resolver": {"resolver_name": "ResponseResolver"},
                    "schema_config": {"schema_name": "UserProfileSchema", "expects": "dict", "data_mapping": "__root__"},
                }
            }
        }
    }
}

# Create a validated ResponseProfile instance
try:
    custom_profile = response_profile_factory(custom_profile_dict)
except ValidationError as e:
    pytest.fail(f"Ad-hoc profile creation failed: {e}")

# Use the custom_profile in your test
# assert isinstance(custom_profile, ResponseProfile)
```

### **Validating Final View Models**

The `AnyTestDisplaySection` tagged union is provided to validate the final
output of a section build, ensuring it matches one of the defined test view
models.

```python
from ..profiles._test_profiles import AnyTestDisplaySection, UserDashboardView
import pytest

# output_data is the dictionary produced by the section builder
# output_data = {"view_type": "user_dashboard_view", "user": {...}, "auth": {...}}
try:
    validated_view = AnyTestDisplaySection.model_validate(output_data)
except ValidationError as e:
    pytest.fail(f"View model validation failed: {e}")

# assert isinstance(validated_view, UserDashboardView)
```
"""
from __future__ import annotations
from typing import List, Dict, Any, Literal, Union, Annotated
from pydantic import BaseModel, Field, EmailStr, ValidationError
import pytest # Added for documentation examples

from ..models.views.base import DisplaySection
from .v3.profile_models import ResponseProfile

# =============================================================================
# 1. Test-Only Pydantic Domain Models
# =============================================================================

class UserProfileSchema(BaseModel):
    """A simple domain model for a user's profile."""
    user_id: str = Field(..., description="The unique identifier for the user.")
    username: str = Field(..., description="The user's username.")
    email: str = Field(..., description="The user's validated email address.")
    title: str = "Default Title"

class UserPermissionsSchema(BaseModel):
    """A simple domain model for a user's permissions."""
    permissions: List[str] = Field(default_factory=list, description="A list of permission strings.")

class ProductDetailsSchema(BaseModel):
    """Domain model for core product information."""
    product_id: str
    product_name: str
    description: str
    price: float

class InventoryStatusSchema(BaseModel):
    """Domain model for product inventory status."""
    stock_level: int
    status: str

class ProductReviewSchema(BaseModel):
    """Domain model for a single product review."""
    review_id: str
    author: str
    rating: int
    comment: str

class ProductReviewListSchema(BaseModel):
    """A list of product reviews."""
    reviews: List[ProductReviewSchema]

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


# =============================================================================
# 2. Test-Only DisplaySection View Models
# =============================================================================

class UserDashboardView(DisplaySection):
    view_type: Literal['user_dashboard_view']
    user: UserProfileSchema
    auth: UserPermissionsSchema

class UserCardView(DisplaySection):
    view_type: Literal['user_card_view']
    user: UserProfileSchema

class UserSummaryView(DisplaySection):
    view_type: Literal['user_summary_view']
    title: str
    summary: UserProfileSchema

class ProjectDashboardView(DisplaySection):
    view_type: Literal['project_dashboard_view']
    title: str
    user_info: UserProfileSchema
    project_metrics: ProjectMetricsSchema

class ActiveUsersTableView(DisplaySection):
    view_type: Literal['active_users_table_view']
    title: str
    users: List[ActiveUserSchema]

class ProductPageView(DisplaySection):
    view_type: Literal['product_page_view']
    product: ProductDetailsSchema
    inventory: InventoryStatusSchema
    reviews: ProductReviewListSchema

# --- Tagged Union for Test-Specific Validation ---
AnyTestDisplaySection = Annotated[
    Union[
        UserDashboardView,
        UserCardView,
        UserSummaryView,
        ProjectDashboardView,
        ActiveUsersTableView,
        ProductPageView,
    ],
    Field(discriminator="view_type"),
]


# =============================================================================
# 3. Raw Dictionary Representations of Profiles
# =============================================================================

USER_DASHBOARD_PROFILE_DICT: Dict[str, Any] = {
    "profile_name": "user_dashboard_profile",
    "version": "3.0",
    "client_sections_order": ["user_dashboard"],
    "section_configs": {
        "user_dashboard": {
            "section_name": "user_dashboard",
            "view": {
                "view_type": "user_dashboard_view",
                "field_mapping": {
                    "user": "user_profile_provider",
                    "auth": "user_permissions_provider",
                },
            },
            "data_providers": {
                "user_profile_provider": {
                    "data_source": {"source": "response", "path": "self.payload.user_data"},
                    "resolver": {"resolver_name": "ResponseResolver"},
                    "schema_config": {"schema_name": "UserProfileSchema", "expects": "dict", "data_mapping": "__root__"},
                },
                "user_permissions_provider": {
                    "data_source": {"source": "response", "path": "self.payload.permissions_data"},
                    "resolver": {"resolver_name": "ResponseResolver"},
                    "schema_config": {"schema_name": "UserPermissionsSchema", "expects": "dict", "data_mapping": "__root__"},
                },
            },
        }
    },
    "default_next_action": None,
}

USER_PROFILE_V3_DICT: Dict[str, Any] = {
    "profile_name": "simple_user_profile",
    "version": "3.0",
    "client_sections_order": ["user_summary"],
    "section_configs": {
        "user_summary": {
            "section_name": "user_summary",
            "view": {
                "view_type": "user_summary_view",
                "field_mapping": {"summary": "main", "title": "main.title"},
            },
            "data_providers": {
                "main": {
                    "data_source": {"source": "response", "path": "self.payload.data.user"},
                    "resolver": {"resolver_name": "response_resolver"},
                    "schema_config": {
                        "schema_name": "UserProfileSchema",
                        "expects": "dict",
                        "data_mapping": {
                            "id": "id",
                            "name": "name",
                            "email": "email",
                            "theme": "preferences.theme",
                            "title": "title",
                        },
                    },
                }
            },
        }
    },
    "default_next_action": None,
}

PROJECT_DASHBOARD_V3_DICT: Dict[str, Any] = {
    "profile_name": "composite_project_dashboard",
    "version": "3.0",
    "client_sections_order": ["dashboard"],
    "section_configs": {
        "dashboard": {
            "section_name": "dashboard",
            "view": {
                "view_type": "project_dashboard_view",
                "field_mapping": {
                    "user_info": "user_provider",
                    "project_metrics": "metrics_provider",
                    "title": "project_info_provider.title",
                },
            },
            "data_providers": {
                "user_provider": {
                    "data_source": {"source": "response", "path": "self.payload.data.user"},
                    "resolver": {"resolver_name": "response_resolver"},
                    "schema_config": {
                        "schema_name": "UserProfileSchema",
                        "expects": "dict",
                        "data_mapping": {
                            "id": "id",
                            "name": "name",
                            "email": "email",
                            "theme": "preferences.theme",
                            "title": "title",
                        },
                    },
                },
                "metrics_provider": {
                    "data_source": {"source": "response", "path": "self.payload.data.project.metrics"},
                    "resolver": {"resolver_name": "response_resolver"},
                    "schema_config": {"schema_name": "ProjectMetricsSchema", "expects": "dict", "data_mapping": "__root__"},
                },
                "project_info_provider": {
                    "data_source": {"source": "response", "path": "self.payload.data.project"},
                    "resolver": {"resolver_name": "response_resolver"},
                    "schema_config": {"schema_name": "ProjectInfoSchema", "expects": "dict", "data_mapping": {"title": "title"}},
                },
            },
        }
    },
    "default_next_action": None,
}

ACTIVE_USERS_V3_DICT: Dict[str, Any] = {
    "profile_name": "active_user_list",
    "version": "3.0",
    "client_sections_order": ["user_table"],
    "section_configs": {
        "user_table": {
            "section_name": "user_table",
            "view": {
                "view_type": "active_users_table_view",
                "field_mapping": {
                    "users": "user_list_provider.users",
                    "title": "user_list_provider.title",
                },
            },
            "data_providers": {
                "user_list_provider": {
                    "data_source": {"source": "response", "path": "self.payload.data.active_users"},
                    "resolver": {"resolver_name": "response_resolver"},
                    "schema_config": {
                        "schema_name": "ActiveUserListSchema",
                        "expects": "dict",
                        "data_mapping": {"title": "title", "users": "users"},
                    },
                }
            },
        }
    },
    "default_next_action": None,
}

PRODUCT_PAGE_PROFILE_DICT: Dict[str, Any] = {
    "profile_name": "product_page_profile",
    "version": "3.0",
    "client_sections_order": ["product_details_section"],
    "section_configs": {
        "product_details_section": {
            "section_name": "product_details_section",
            "view": {
                "view_type": "product_page_view",
                "field_mapping": {
                    "product": "product_details_provider",
                    "inventory": "inventory_status_provider",
                    "reviews": "product_reviews_provider",
                },
            },
            "data_providers": {
                "product_details_provider": {
                    "data_source": {"source": "response", "path": "self.payload.product"},
                    "resolver": {"resolver_name": "ResponseResolver"},
                    "schema_config": {"schema_name": "ProductDetailsSchema", "expects": "dict", "data_mapping": "__root__"},
                },
                "inventory_status_provider": {
                    "data_source": {"source": "response", "path": "self.payload.inventory"},
                    "resolver": {"resolver_name": "ResponseResolver"},
                    "schema_config": {"schema_name": "InventoryStatusSchema", "expects": "dict", "data_mapping": "__root__"},
                },
                "product_reviews_provider": {
                    "data_source": {"source": "response", "path": "self.payload.reviews"},
                    "resolver": {"resolver_name": "ResponseResolver"},
                    "schema_config": {"schema_name": "ProductReviewListSchema", "expects": "dict", "data_mapping": "__root__"},
                },
            },
        }
    },
    "default_next_action": None,
}


# Expose all defined raw profiles in a dictionary for easy registration
DEFINED_PROFILES_RAW: Dict[str, Dict[str, Any]] = {
    "user_dashboard_profile": USER_DASHBOARD_PROFILE_DICT,
    "simple_user_profile": USER_PROFILE_V3_DICT,
    "composite_project_dashboard": PROJECT_DASHBOARD_V3_DICT,
    "active_user_list": ACTIVE_USERS_V3_DICT,
    "product_page_profile": PRODUCT_PAGE_PROFILE_DICT,
}


# =============================================================================
# 4. Lazy-Loading Factory Functions
# =============================================================================

_profile_instance_cache: Dict[str, ResponseProfile] = {}

def get_profile_instance(profile_name: str) -> ResponseProfile:
    """
    Lazily creates, validates, and caches a ResponseProfile instance from the
    raw dictionaries defined in this module.

    This is the recommended way to access profiles in tests to avoid
    re-parsing the same dictionary multiple times.

    Args:
        profile_name: The key of the profile in DEFINED_PROFILES_RAW.

    Returns:
        A validated and cached ResponseProfile instance.

    Raises:
        KeyError: If the profile_name is not found.
        ValidationError: If the raw profile dictionary is invalid.
    """
    if profile_name not in _profile_instance_cache:
        # Look up the raw dictionary
        profile_dict = DEFINED_PROFILES_RAW[profile_name]
        
        # Parse and validate the model
        instance = ResponseProfile.model_validate(profile_dict)
        
        # Cache the instance
        _profile_instance_cache[profile_name] = instance

    return _profile_instance_cache[profile_name]


def response_profile_factory(payload: Dict[str, Any]) -> ResponseProfile:
    """
    Factory function to create a ResponseProfile instance by taking its raw instance.
    This is useful for testing custom or dynamically generated profile configurations
    that are not part of DEFINED_PROFILES_RAW.

    Args:
        payload: A raw dictionary representing a ResponseProfile.

    Returns:
        A validated ResponseProfile instance.

    Raises:
        ValidationError: If the raw profile dictionary is invalid.
    """
    return ResponseProfile.model_validate(payload)