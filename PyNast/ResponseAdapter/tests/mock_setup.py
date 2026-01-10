"""
Mock Setup for Response Adapter Tests

This file contains all mock definitions, data samples, and concrete
component implementations required for testing the Response Adapter pipeline.
This centralizes test setup and promotes reuse across different test files.
"""

from typing import Any, Dict, List, Optional, Callable, Type
import pandas as pd
from pydantic import BaseModel, Field, ValidationError

# --- Import Interfaces and Base Classes ---
from ..adapter.interfaces import IAdapterInput
from ..adapter.context import ResponseAdapterContext
# from ..factories.base_factory import BaseSectionFactory
from ..resolvers.resolver_base import BaseResolver
from ..resolvers.resolvers import ResponseResolver # NEW: Import actual ResponseResolver
# from ..models.strategies import PydanticSchemaStrategy
from ..profiles.v3.profile_models import SchemaConfig, ViewConfig, ResponseProfile


# --- Import Internal Models for Proxy Creation ---
from PyNast.services.resbuilder.models.internal import (
    InternalPayload,
    InternalSuccessResponse,
    GenericPayload,
    DataFramePayload,
    InternalResponse,
    ErrorDetails, # Added for InternalErrorResponse
    InternalErrorResponse # Added for create_test_proxy
)

# ==================================================================
# 1. Mock Schema and View Model Definitions
# ==================================================================

class DataFrameTableSchema(BaseModel):
    """A mock domain model for testing, representing a table."""
    records: List[Dict[str, Any]] = Field(default_factory=list)
    columns: Optional[List[str]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class RecordViewSection(BaseModel):
    """A mock view model for testing, representing a section containing tables."""
    view_type: str = "record_view"
    tables: List[DataFrameTableSchema]
    weight: int = 1


# ==================================================================
# 2. Mock Data Samples
# ==================================================================

MOCK_RAW_DATA = {
    "raw_records": [
        {"id": 1, "name": "Alice", "value": 10.5},
        {"id": 2, "name": "Bob", "value": 22.0},
    ],
    "source": "mock_source"
}



MOCK_TRANSFORMED_DATA = {
    "records": [
        {"id": 1, "name": "Alice", "value": 10.5},
        {"id": 2, "name": "Bob", "value": 22.0},
    ]
}


test_builder_profile = {
    "profile_name": "TEST_BUILDER_PROFILE",
    "version": "1.0",
    "client_sections_order": ["tables_view"],
    "section_configs": {
        "tables_view": {
            "section_name": "tables_view",
            "resolver": {
                "resolver_name": "ResponseResolver",
                "resolver_mode": "sync",
                "resolver_kwargs": {}
            },
            # "transformer": {
            #     "transformer_name": "None",
            #     "transformer_kwargs": {}
            # },
            "data_source": {
                # Placeholder, as per DataSourceConfig in profile_models.py
                "input_type": "django.QuerySet",
                # Placeholder, as per DataSourceConfig in profile_models.py
                "output_type": "ninja.ModelSchema",
                "source": "response",  # Placeholder, as per DataSourceConfig in profile_models.py
                # Placeholder, must start with 'self.'
                "path": "self.data.project.tables"
            },
            "schema": {
                "schema_id": "table_schema_id",  # Placeholder
                "schema_name": "project_table_schema",
                # Placeholder for Type
                "schema_class": None,
                "details": {},
                "fields": {},
                "data_field": "tables",
                "flags": {},
                # Moved from 'params' to 'metadata'
                "metadata": {"title": "User Data"},
            },
            "view": {
                "view_class": None,
                "factory_name": "section_factory",
                "section_name": "table_view",
                # "expected_columns": [],
                "description": "",
                # "weight": 1,
                "metadata": {"source": "integration_test"}
            }
        }
    }
}

# ==================================================================
# 2.1. Internal Response Response 
# ==================================================================
import pandas as pd
MOCK_INTERNAL_SUCCESS_RESPONSE = InternalSuccessResponse(
    message="Success",
    payload=DataFramePayload(data=pd.DataFrame(MOCK_RAW_DATA["raw_records"])),
    metadata={"response_profile": "TEST_BUILDER_PROFILE", "action_name": "test_action"}
)



# ==================================================================
# 3. Component Implementations
# ==================================================================

# --- A. Resolver (using actual ResponseResolver) ---
# MockPayloadResolver is replaced by the actual ResponseResolver
# The ResponseResolver is designed to work with IAdapterInput (data_context)
# and extract the internal_payload, which is exactly what create_test_proxy provides.

# --- B. Mock Transformer ---
def simple_transformer(data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
    """
    A concrete transformer function that processes resolved data.
    Transforms 'raw_records' to 'records'.
    """
    if "raw_records" in data:
        return {"records": data["raw_records"]}
    return {"records": []}




# ==================================================================
# 4. Helper Functions
# ==================================================================

def create_test_proxy(payload: Optional[InternalPayload] = None) -> IAdapterInput:
    """
    Creates a proxy input (ResponseAdapterContext) for testing.
    It can simulate either a success or an error response.
    """
    internal_response: InternalErrorResponse | InternalSuccessResponse
    
    if payload:
        internal_response = InternalSuccessResponse(
            message="Test Data",
            payload=payload,
            metadata={"response_profile": "TEST_BUILDER_PROFILE", "action_name": "test_action"}
        )
    else:
        # Simulate an error response, which has no payload
        internal_response = InternalErrorResponse(
            error=ErrorDetails(message="test error", code="TEST", error_type="Test")
        )
    return ResponseAdapterContext(internal_response)


def create_test_profile(profile: Dict[str, Any]) -> ResponseProfile:
    return ResponseProfile(**profile)



def create_records_df(records: List[Dict[str, Any]]) -> pd.DataFrame:
    """
    Creates a DataFrame from a list of records.
    """
    return pd.DataFrame(records)

def create_record_view_section(
    records: List[Dict[str, Any]],
    view_type: str = "record_view",
    weight: int = 1,
    columns: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> RecordViewSection:
    """
    Helper function to create a RecordViewSection directly for testing purposes.

    Args:
        records (List[Dict[str, Any]]): The list of data records for the table.
        view_type (str): The view_type for the RecordViewSection. Defaults to "record_view".
        weight (int): The weight for the RecordViewSection. Defaults to 1.
        columns (Optional[List[str]]): Optional list of column names for the DataFrameTableSchema.
        metadata (Optional[Dict[str, Any]]): Optional metadata for the DataFrameTableSchema.

    Returns:
        RecordViewSection: A fully constructed RecordViewSection Pydantic model.
    """
    # Create the nested DataFrameTableSchema
    table_schema = DataFrameTableSchema(
        records=records,
        columns=columns,
        metadata=metadata if metadata is not None else {}
    )

    # Create the RecordViewSection
    record_view_section = RecordViewSection(
        view_type=view_type,
        tables=[table_schema],
        weight=weight
    )
    return record_view_section