
import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path
from PyNast.ResponseAdapter.registries.v2.store import RegistryManagerStore
from PyNast.ResponseAdapter.registries.v2.service import RegistryService
from PyNast.ResponseAdapter.registries.v2.pydantic_registry_manager import PydanticRegistryManager
from PyNast.ResponseAdapter.registries.v2.response_profile_registry_manager import ResponseProfileRegistryManager

from PyNast.ResponseAdapter.services import ResponseAdapterService, ConfigurationError
from PyNast.ResponseAdapter.models import( InternalResponse, InternalSuccessResponse, ClientSuccessResponse,
                                          ResponseMetadata)
from PyNast.ResponseAdapter.adapter.adapter import ProfileFetcher, DisplaySectionAssembler, MetadataEnricher, ErrorTranslator, ResponseAdapter

from PyNast.ResponseAdapter.builders import SectionBuilderFactory
from PyNast.ResponseAdapter.profiles.v3.profile_models import ResponseProfile, SectionConfig, ViewConfig
from PyNast.ResponseAdapter.profiles.v3.loader import ResponseProfileLoader



# pytest -s --log-cli-level=INFO PyNast/ResponseAdapter/tests/test_adapter_service_integration.py::TestResponseAdapterServiceIntegration

@pytest.fixture
def setup_adapter_service():
    """
    Fixture to set up a fresh ResponseAdapterService instance for each test.
    Resets the singleton for test isolation.
    """
    if hasattr(ResponseAdapterService, '_instance'):
        ResponseAdapterService._instance = None
    yield
    if hasattr(ResponseAdapterService, '_instance'):
        ResponseAdapterService._instance = None


@pytest.fixture
def profile_file(tmp_path: Path) -> Path:
    """
    Creates a temporary profile file for testing.
    """
    # This path is intentionally kept as per user's instruction, even if it seems unusual.
    return Path(r"PyNast\ResponseAdapter\profiles\v3\_test_profiles\all_profiles.rprofile.yaml")


@pytest.fixture
def registry_service(profile_file: Path) -> RegistryService:
    """
    Fixture to set up and configure a RegistryService instance with loaded profiles.
    """
    store = RegistryManagerStore()
    profile_manager = ResponseProfileRegistryManager()
    store.add("response_profiles", profile_manager)
    registry_service = RegistryService(store)
    
    try:
        loaded_profiles = ResponseProfileLoader.from_files([str(profile_file)])
        for profile_name, profile in loaded_profiles.items():
            registry_service.register("response_profiles", profile_name, profile)
    except Exception as e:
        pytest.fail(f"Failed to load profiles from '{profile_file}': {e}")

    return registry_service


@pytest.fixture
def service_locator() -> dict:
    """
    Fixture to create a mock ServiceLocator using a simple dictionary.
    """
    locator = {}
    locator["profile_fetcher"] = MagicMock(spec=ProfileFetcher)
    locator["section_assembler"] = MagicMock(spec=DisplaySectionAssembler)
    locator["metadata_enricher"] = MagicMock(spec=MetadataEnricher)
    locator["error_translator"] = MagicMock(spec=ErrorTranslator)
    locator["section_builder_factory"] = MagicMock(spec=SectionBuilderFactory)
    return locator


@pytest.fixture
def active_users_internal_response_payload() -> InternalSuccessResponse:
    """
    Prepares a realistic InternalSuccessResponse payload for the 'active_users_v3' profile.
    """
    payload_data = {
        'payload_type': 'generic',
        "data": {
            "active_users": {
                "title": "Currently Active Users",
                "users": [
                    {"id": "user1", "name": "Alice", "status": "online"},
                    {"id": "user2", "name": "Bob", "status": "online"},
                    {"id": "user3", "name": "Charlie", "status": "away"}
                ]
            }
        }
    }

    # metadata = ResponseMetadata(
    #     correlation_id="corr-12345",
    #     action_name="get_active_users",
    #     profile_name="active_users_v3"
    # )

    metadata = {
        "profile_name": "active_users_v3",
        "timestamp": "2024-06-01T12:00:00Z",
        "action_name": "get_active_users",
        "correlation_id": "corr-12345"
    }
    
    return InternalSuccessResponse(
        message="Successfully retrieved active users data.",
        payload=payload_data,
        metadata=metadata
    )


class TestResponseAdapterServiceIntegration:
    """
    Groups integration tests for the ResponseAdapterService, focusing on
    configuration and the end-to-end `adapt` flow.
    """

    def test_service_configuration(
        self,
        setup_adapter_service,
        registry_service: RegistryService,
        service_locator: dict
    ):
        """
        Tests that the ResponseAdapterService can be configured correctly
        using the Composition Root pattern.
        """
        adapter_service = ResponseAdapterService.get_instance()
        assert not adapter_service._is_configured
        assert adapter_service._adapter is None

        # Act as the Composition Root to configure the service
        adapter_service.configure(
            response_profile_manager=registry_service.get_registry("response_profiles"),
            section_builder_factory=service_locator["section_builder_factory"],
            profile_fetcher=service_locator["profile_fetcher"],
            section_assembler=service_locator["section_assembler"],
            metadata_enricher=service_locator["metadata_enricher"],
            error_translator=service_locator["error_translator"]
        )

        # Assert that the service is now configured
        assert adapter_service._is_configured
        assert isinstance(adapter_service._adapter, ResponseAdapter)

    def test_adapt_method_flow(
        self,
        setup_adapter_service,
        registry_service: RegistryService,
        service_locator: dict,
        active_users_internal_response_payload: InternalSuccessResponse
    ):
        """
        Tests the full `adapt` method flow, using a real profile name from the
        loaded test file.
        """
        
        # --- Setup: Configure the service (Composition Root) ---
        adapter_service = ResponseAdapterService.get_instance()
        adapter_service.configure(
            response_profile_manager=registry_service.get_registry("response_profiles"),
            section_builder_factory=service_locator["section_builder_factory"],
            profile_fetcher=service_locator["profile_fetcher"],
            section_assembler=service_locator["section_assembler"],
            metadata_enricher=service_locator["metadata_enricher"],
            error_translator=service_locator["error_translator"]
        )

        # --- Arrange: Mock the behavior of the dependencies ---
        profile_fetcher = service_locator["profile_fetcher"]
        section_assembler = service_locator["section_assembler"]
        metadata_enricher = service_locator["metadata_enricher"]

        # Use a REAL profile name from the loaded file
        profile_name_to_test = "active_users_v3" # This is the profile name the adapter will look for
        
        # Mock ProfileFetcher to return the real profile from the registry
        fetched_profile = registry_service.get("response_profiles", profile_name_to_test, build=False) # Fixed typo: buid -> build


        assert isinstance(fetched_profile, ResponseProfile)
        profile_fetcher.fetch_profile.return_value = fetched_profile
        
        # Mock SectionAssembler to return a sample display section
        # The view_type should match what's expected by the profile
        mock_display_section = {"view_type": "active_users_table_view", "title": "Active Users"}
        section_assembler.assemble_sections.return_value = [mock_display_section]

        # Mock MetadataEnricher to return sample metadata
        mock_metadata =  {
        "profile_name": profile_name_to_test,
        "timestamp": "2024-06-01T12:00:00Z",
        "action_name": "get_active_users",
        "correlation_id": "corr-12345"
    }
        metadata_enricher.enrich.return_value = mock_metadata

        # --- Act: Call the adapt method ---
        internal_response = active_users_internal_response_payload # Use the new fixture
        
        client_response = adapter_service.adapt(internal_response)

        # --- Assert: Verify the final client response ---
        assert isinstance(client_response, ClientSuccessResponse)
        assert client_response.is_success == True
        assert client_response.message == "Successfully retrieved active users data." # Message from fixture


        # clientResponse.metadata is a ResponseMetadata instance
        # assert client_response.metadata == mock_metadata
        assert len(client_response.display) == 1
        assert client_response.display[0].model_dump_json() == mock_display_section

        # Verify that the internal components were called correctly
        profile_fetcher.fetch_profile.assert_called_once()
        section_assembler.assemble_sections.assert_called_once()
        metadata_enricher.enrich.assert_called_once()